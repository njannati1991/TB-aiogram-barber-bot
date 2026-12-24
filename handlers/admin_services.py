from aiogram import F, Router, types
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from local_settings import ADMIN_ID
from services.service_service import (
    create_service,
    get_all_services,
    get_service_by_id,
    update_service_price
)
from states.admin_states import AddServiceStates as Add, EditServiceStates as Edit
from keyboards.admin_kb import (
    get_services_menu_kb,
    get_services_list_kb,
    get_service_actions_kb,
    get_after_create_service_kb
)

admin_services_router = Router(name="admin_services")
# امنیت روتر برای ادمین در چت خصوصی
admin_services_router.message.filter(F.chat.type == "private", F.from_user.id == ADMIN_ID)
admin_services_router.callback_query.filter(F.message.chat.type == "private", F.from_user.id == ADMIN_ID)


# ۱. کلیک روی دکمه کیبورد اصلی -> نمایش منوی اینلاین
@admin_services_router.message(StateFilter(None), F.text == "✂️ مدیریت سرویس‌ها")
async def show_services_menu(message: types.Message):
    await message.answer(
        "✂️ <b>بخش مدیریت سرویس‌ها</b>\nیکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=get_services_menu_kb()
    )


# دکمه بازگشت به منوی سرویس‌ها
@admin_services_router.callback_query(F.data == "admin_service_menu")
async def back_to_services_menu(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "✂️ <b>بخش مدیریت سرویس‌ها</b>\nیکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=get_services_menu_kb()
    )
    await callback.answer()


# لغو هر فرایندی در این روتر با /cancel
@admin_services_router.message(Command("cancel"))
async def cancel_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ عملیات لغو شد.", reply_markup=get_services_menu_kb())


# ۲. شروع ثبت سرویس جدید
@admin_services_router.callback_query(F.data == "admin_service_add")
async def start_add_service(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(Add.waiting_for_title)
    await callback.message.answer("لطفاً <b>نام خدمت</b> را وارد کنید (مثال: اصلاح مو):\n(برای لغو: /cancel)")
    await callback.answer()


@admin_services_router.message(Add.waiting_for_title)
async def get_title(message: types.Message, state: FSMContext):
    title = (message.text or "").strip()
    if not title or title.startswith("/"):
        await message.answer("نام خدمت نامعتبر است. لطفاً یک عنوان بنویسید:")
        return

    await state.update_data(title=title)
    await state.set_state(Add.waiting_for_duration)
    await message.answer("مدت زمان خدمت را به <b>دقیقه</b> وارد کنید (مثال: 30):")


@admin_services_router.message(Add.waiting_for_duration)
async def get_duration(message: types.Message, state: FSMContext):
    val = (message.text or "").strip()
    if not val.isdecimal() or not (1 <= int(val) <= 1440):
        await message.answer("مدت زمان باید عددی بین ۱ تا ۱۴۴۰ دقیقه باشد:")
        return

    await state.update_data(duration_minutes=int(val))
    await state.set_state(Add.waiting_for_price)
    await message.answer("قیمت را به <b>تومان</b> و بدون جداکننده وارد کنید (مثال: 250000):")


@admin_services_router.message(Add.waiting_for_price)
async def get_price(message: types.Message, state: FSMContext, session: AsyncSession):
    val = (message.text or "").strip()
    if not val.isdecimal() or int(val) <= 0:
        await message.answer("قیمت باید عدد مثبت باشد. مجدداً وارد کنید:")
        return

    data = await state.get_data()
    service = await create_service(
        session,
        title=data["title"],
        duration_minutes=data["duration_minutes"],
        price=int(val)
    )
    await state.clear()
    await message.answer(
        f"✅ خدمت <b>{service.title}</b> با قیمت <b>{service.price:,} تومان</b> ثبت شد.\nحالا چه کاری می‌خواهید انجام دهید؟",
        reply_markup=get_after_create_service_kb()
    )


# ۳. نمایش لیست سرویس‌ها جهت انتخاب برای ویرایش
@admin_services_router.callback_query(F.data == "admin_service_list")
async def list_services(callback: types.CallbackQuery, session: AsyncSession, state: FSMContext):
    await state.clear()
    services = await get_all_services(session)
    if not services:
        await callback.message.edit_text(
            "⚠️ هنوز هیچ خدمتی ثبت نشده است.",
            reply_markup=get_services_menu_kb()
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        "📋 لیست خدمات سالن:\nجهت مشاهده جزئیات یا ویرایش روی سرویس مورد نظر کلیک کنید:",
        reply_markup=get_services_list_kb(services)
    )
    await callback.answer()


# ۴. انتخاب یک سرویس و نمایش جزئیات آن
@admin_services_router.callback_query(F.data.startswith("srv_edit_"))
async def select_service(callback: types.CallbackQuery, session: AsyncSession):
    service_id = int(callback.data.split("_")[2])
    service = await get_service_by_id(session, service_id)
    if not service:
        await callback.answer("سرویس یافت نشد!", show_alert=True)
        return

    text = (
        f"✂️ <b>مشخصات خدمت:</b>\n\n"
        f"🔹 <b>عنوان:</b> {service.title}\n"
        f"⏱ <b>مدت زمان:</b> {service.duration_minutes} دقیقه\n"
        f"💰 <b>قیمت:</b> {service.price:,} تومان\n"
    )
    await callback.message.edit_text(text, reply_markup=get_service_actions_kb(service.id))
    await callback.answer()


# ۵. درخواست ویرایش قیمت
@admin_services_router.callback_query(F.data.startswith("srv_change_price_"))
async def prompt_new_price(callback: types.CallbackQuery, state: FSMContext):
    service_id = int(callback.data.split("_")[3])
    await state.update_data(target_service_id=service_id)
    await state.set_state(Edit.waiting_for_new_price)
    await callback.message.answer("قیمت جدید را به <b>تومان</b> ارسال کنید:\n(برای لغو: /cancel)")
    await callback.answer()


# ۶. ذخیره قیمت جدید در دیتابیس
@admin_services_router.message(Edit.waiting_for_new_price)
async def save_new_price(message: types.Message, state: FSMContext, session: AsyncSession):
    val = (message.text or "").strip()
    if not val.isdecimal() or int(val) <= 0:
        await message.answer("قیمت نامعتبر است. لطفاً عدد مثبت وارد کنید:")
        return

    data = await state.get_data()
    service_id = data["target_service_id"]
    new_price = int(val)

    success = await update_service_price(session, service_id=service_id, new_price=new_price)
    await state.clear()

    if success:
        await message.answer(
            f"✅ قیمت جدید با موفقیت روی <b>{new_price:,} تومان</b> تنظیم شد.",
            reply_markup=get_services_menu_kb()
        )
    else:
        await message.answer("⚠️ خطا در ویرایش سرویس.", reply_markup=get_services_menu_kb())
