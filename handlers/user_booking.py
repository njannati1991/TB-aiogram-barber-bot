# handlers/user_booking.py
from datetime import date, time
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from local_settings import ADMIN_ID
from database.models import User, Service
from states.user_states import UserBookingStates
from keyboards.main_kb import get_user_main_kb
from keyboards.admin_kb import get_admin_booking_action_kb
from keyboards.user_kb import (
    get_services_kb,
    get_days_kb,
    get_slots_kb,
    get_request_phone_kb,
    get_booking_confirm_kb,
)
from services.service_service import get_all_services, get_service_by_id
from services.booking_service import get_available_slots, create_booking
from utils.jalali import format_jalali_date

user_booking_router = Router()


# ۱. شروع فرآیند رزرو نوبت
@user_booking_router.message(F.text == "💇‍♂️ رزرو نوبت جدید")
async def start_booking_flow(message: Message, state: FSMContext, session: AsyncSession):
    await state.clear()
    services = await get_all_services(session)
    active_services = [s for s in services if s.is_active]

    if not active_services:
        await message.answer("⚠️ در حال حاضر هیچ خدمتی در سیستم تعریف نشده است.")
        return

    await state.set_state(UserBookingStates.waiting_for_service)
    await message.answer(
        "لطفاً خدمت مورد نظرتان را انتخاب کنید:",
        reply_markup=get_services_kb(active_services),
    )


# لغو رزرو در هر مرحله
@user_booking_router.callback_query(F.data == "cancel_booking")
async def cancel_booking_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.message.answer(
        "❌ فرآیند رزرو لغو شد.", reply_markup=get_user_main_kb()
    )
    await callback.answer()


@user_booking_router.message(UserBookingStates.waiting_for_phone, F.text == "❌ انصراف")
async def cancel_booking_message(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "❌ فرآیند رزرو لغو شد.", reply_markup=get_user_main_kb()
    )


# ۲. انتخاب خدمت -> نمایش روزها
@user_booking_router.callback_query(
    UserBookingStates.waiting_for_service, F.data.startswith("book_service:")
)
async def select_service(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    service_id = int(callback.data.split(":")[1])
    service = await get_service_by_id(session, service_id)

    if not service:
        await callback.answer("سرویس یافت نشد!", show_alert=True)
        return

    await state.update_data(
        service_id=service.id,
        service_title=service.title,
        service_duration=service.duration_minutes,
        service_price=service.price,
    )
    await state.set_state(UserBookingStates.waiting_for_date)
    await callback.message.edit_text(
        f"سرویس انتخابی: **{service.title}**\n"
        f"مدت زمان: {service.duration_minutes} دقیقه\n"
        f"مبلغ: {service.price:,} تومان\n\n"
        "لطفاً تاریخ مورد نظرتان را انتخاب کنید:",
        reply_markup=get_days_kb(7),
        parse_mode="Markdown",
    )
    await callback.answer()


# بازگشت به لیست خدمات
@user_booking_router.callback_query(
    UserBookingStates.waiting_for_date, F.data == "back_to_services"
)
async def back_to_services(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    services = await get_all_services(session)
    active_services = [s for s in services if s.is_active]
    await state.set_state(UserBookingStates.waiting_for_service)
    await callback.message.edit_text(
        "لطفاً خدمت مورد نظرتان را انتخاب کنید:",
        reply_markup=get_services_kb(active_services),
    )
    await callback.answer()


# ۳. انتخاب تاریخ -> محاسبه اسلات‌ها با موتور Slot Engine
@user_booking_router.callback_query(
    UserBookingStates.waiting_for_date, F.data.startswith("book_date:")
)
async def select_date(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    date_str = callback.data.split(":")[1]
    target_date = date.fromisoformat(date_str)
    data = await state.get_data()

    duration = data.get("service_duration", 30)

    # صدا زدن موتور اسلات
    slots = await get_available_slots(session, target_date, duration)

    if not slots:
        await callback.answer(
            "متأسفانه در این تاریخ هیچ نوبت خالی یا ساعت کاری فعالی وجود ندارد. لطفاً روز دیگری را انتخاب کنید.",
            show_alert=True,
        )
        return

    await state.update_data(booking_date=date_str)
    await state.set_state(UserBookingStates.waiting_for_slot)

    formatted_date = format_jalali_date(target_date)
    await callback.message.edit_text(
        f"تاریخ انتخابی: **{formatted_date}**\n"
        f"خدمت: **{data.get('service_title')}**\n\n"
        "یکی از ساعت‌های آزاد زیر را انتخاب کنید:",
        reply_markup=get_slots_kb(slots),
        parse_mode="Markdown",
    )
    await callback.answer()


# بازگشت به انتخاب تاریخ
@user_booking_router.callback_query(
    UserBookingStates.waiting_for_slot, F.data == "back_to_dates"
)
async def back_to_dates(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserBookingStates.waiting_for_date)
    data = await state.get_data()
    await callback.message.edit_text(
        f"سرویس انتخابی: **{data.get('service_title')}**\n"
        "لطفاً تاریخ مورد نظرتان را انتخاب کنید:",
        reply_markup=get_days_kb(7),
    )
    await callback.answer()


# ۴. انتخاب اسلات زمانی
@user_booking_router.callback_query(
    UserBookingStates.waiting_for_slot, F.data.startswith("book_slot:")
)
async def select_slot(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    # با maxsplit=1 جدا می‌کنیم تا ساعت و دقیقه (مثلاً 14:30) با هم بمونن
    time_str = callback.data.split(":", maxsplit=1)[1]
    await state.update_data(slot_time=time_str)

    # بررسی ثبت بودن شماره موبایل کاربر
    user_query = select(User).where(User.telegram_id == callback.from_user.id)
    user_result = await session.execute(user_query)
    user = user_result.scalar_one_or_none()

    if not user or not user.phone_number:
        # شماره ثبت نیست، هدایت به دریافت شماره تماس
        await state.set_state(UserBookingStates.waiting_for_phone)
        await callback.message.delete()
        await callback.message.answer(
            "جهت هماهنگی و تایید نهایی نوبت، نیاز به شماره تماس شما داریم.\n"
            "لطفاً دکمه زیر را لمس کنید تا شماره شما ارسال شود:",
            reply_markup=get_request_phone_kb(),
        )
        await callback.answer()
        return

    # اگر شماره از قبل بود، نمایش فاکتور نهایی تایید
    await show_confirmation_summary(callback.message, state)
    await callback.answer()


# ۵. دریافت شماره تماس و ذخیره در دیتابیس
@user_booking_router.message(UserBookingStates.waiting_for_phone, F.contact)
async def receive_contact(message: Message, state: FSMContext, session: AsyncSession):
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = f"+{phone}"

    # آپدیت شماره کاربر
    user_query = select(User).where(User.telegram_id == message.from_user.id)
    user_result = await session.execute(user_query)
    user = user_result.scalar_one_or_none()

    if user:
        user.phone_number = phone
        await session.commit()

    await message.answer("شماره تماس شما با موفقیت ذخیره شد.", reply_markup=get_user_main_kb())
    await show_confirmation_summary(message, state)


async def show_confirmation_summary(message: Message, state: FSMContext):
    """نمایش پیش‌فاکتور و خلاصه رزرو برای تایید نهایی"""
    await state.set_state(UserBookingStates.waiting_for_confirmation)
    data = await state.get_data()
    target_date = date.fromisoformat(data["booking_date"])
    formatted_date = format_jalali_date(target_date)

    summary = (
        "📋 **پیش‌نمایش نوبت انتخابی شما:**\n\n"
        f"▫️ **خدمت:** {data.get('service_title')}\n"
        f"▫️ **تاریخ:** {formatted_date}\n"
        f"▫️ **ساعت شروع:** {data.get('slot_time')}\n"
        f"▫️ **مدت زمان:** {data.get('service_duration')} دقیقه\n"
        f"▫️ **مبلغ پرداختی:** {data.get('service_price', 0):,} تومان\n\n"
        "آیا اطلاعات مورد تایید است؟"
    )
    await message.answer(
        summary, reply_markup=get_booking_confirm_kb(), parse_mode="Markdown"
    )


# ۶. ثبت نهایی نوبت در دیتابیس و اطلاع‌رسانی به ادمین
@user_booking_router.callback_query(
    UserBookingStates.waiting_for_confirmation, F.data == "confirm_booking_final"
)
async def confirm_booking(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
):
    data = await state.get_data()
    target_date = date.fromisoformat(data["booking_date"])
    start_t = time.fromisoformat(data["slot_time"])

    # ایجاد نوبت با قفل و بررسی عدم تداخل
    booking = await create_booking(
        session=session,
        user_id=callback.from_user.id,
        service_id=data["service_id"],
        booking_date=target_date,
        start_time=start_t,
        duration_minutes=data["service_duration"],
    )

    if not booking:
        await callback.answer(
            "متأسفانه این ساعت در همین لحظه رزرو شد! لطفاً ساعت دیگری انتخاب کنید.",
            show_alert=True,
        )
        return

    # دریافت اطلاعات کامل کاربر از دیتابیس برای ارسال شماره به ادمین
    user_query = select(User).where(User.telegram_id == callback.from_user.id)
    user_res = await session.execute(user_query)
    client_user = user_res.scalar_one_or_none()

    client_phone = client_user.phone_number if (client_user and client_user.phone_number) else "ثبت نشده"
    client_name = client_user.full_name if (client_user and client_user.full_name) else callback.from_user.full_name

    # اطلاع‌رسانی به کاربر
    await state.clear()
    await callback.message.delete()
    await callback.message.answer(
        "✅ درخواست نوبت شما با موفقیت ثبت شد و برای مدیریت ارسال گردید.\n"
        "به محض تایید توسط آرایشگر، از طریق همین بات به شما پیام داده خواهد شد.",
        reply_markup=get_user_main_kb(),
    )

    # ارسال نوتیفیکیشن حاوی شماره موبایل برای ادمین
    jalali_str = format_jalali_date(target_date)
    start_str = start_t.strftime("%H:%M")
    admin_text = (
        "🔔 *درخواست نوبت جدید ثبت شد!*\n\n"
        f"👤 مشتری: {client_name}\n"
        f"📞 شماره تماس: `{client_phone}`\n"
        f"✂️ خدمت: {data['service_title']}\n"
        f"📅 تاریخ: {jalali_str}\n"
        f"🕒 ساعت: {start_str}\n"
        f"💰 مبلغ: {data['service_price']:,} تومان\n"
        f"🆔 شناسه رزرو: #{booking.id}"
    )

    try:
        await callback.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_text,
            parse_mode="Markdown",
            reply_markup=get_admin_booking_action_kb(booking.id)
        )
    except Exception as e:
        print(f"Error notifying admin: {e}")

    await callback.answer()




from services.booking_service import get_business_profile

@user_booking_router.message(F.text == "ℹ️ درباره سالن و تماس")
async def show_about_salon(message: Message, session: AsyncSession) -> None:
    """نمایش اطلاعات و راه‌های ارتباطی سالن به مشتری"""
    profile = await get_business_profile(session=session)
    
    if not profile:
        # مقدار پیش‌فرض اگر پروفایل هنوز توسط ادمین تنظیم نشده باشد
        salon_name = "سالن آرایشگاه"
        address = "هنوز ثبت نشده است."
        phone = "ثبت نشده"
    else:
        salon_name = profile.name
        address = profile.address or "ثبت نشده است."
        phone = profile.phone or "ثبت نشده"

    text = (
        f"🏪 *{salon_name}*\n\n"
        f"📍 *آدرس:* {address}\n"
        f"📞 *شماره تماس:* `{phone}`\n\n"
        f"✨ برای رزرو نوبت، از دکمه «💇‍♂️ رزرو نوبت جدید» در منوی اصلی استفاده کنید."
    )

    await message.answer(text, parse_mode="Markdown")

