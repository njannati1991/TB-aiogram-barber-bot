from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import BookingStatus
from keyboards.user_kb import get_cancel_booking_kb
from local_settings import ADMIN_ID
from services.booking_service import get_user_active_bookings, cancel_user_booking
from utils.jalali import format_jalali_date

user_bookings_mgmt_router = Router()


@user_bookings_mgmt_router.message(F.text == "📋 نوبت‌های من")
async def show_my_bookings(message: Message, session: AsyncSession):
    """نمایش نوبت‌های فعال و آینده کاربر"""
    user_id = message.from_user.id
    bookings = await get_user_active_bookings(session=session, user_id=user_id)

    if not bookings:
        await message.answer(
            "📋 شما در حال حاضر هیچ نوبت فعالی ندارید.\n"
            "می‌توانید از منوی اصلی گزینه «💇‍♂️ رزرو نوبت جدید» را انتخاب کنید."
        )
        return

    await message.answer(f"📋 *نوبت‌های فعال شما* ({len(bookings)} مورد):\n", parse_mode="Markdown")

    for booking in bookings:
        # ترجمه وضعیت به برچسب فارسی خوانا
        status_label = "⏳ در انتظار تأیید سالن" if booking.status == BookingStatus.PENDING else "✅ تأیید شده"
        
        jalali_date_str = format_jalali_date(booking.booking_date)
        start_time_str = booking.start_time.strftime("%H:%M")
        end_time_str = booking.end_time.strftime("%H:%M")

        booking_card = (
            f"🆔 *شناسه نوبت:* #{booking.id}\n"
            f"✂️ *خدمت:* {booking.service.title}\n"
            f"📅 *تاریخ:* {jalali_date_str}\n"
            f"🕒 *ساعت:* {start_time_str} تا {end_time_str}\n"
            f"💰 *مبلغ:* {booking.service.price:,} تومان\n"
            f"📌 *وضعیت:* {status_label}\n"
        )

        # ارسال هر نوبت با دکمه لغو مخصوص خودش
        await message.answer(
            text=booking_card,
            parse_mode="Markdown",
            reply_markup=get_cancel_booking_kb(booking_id=booking.id)
        )


@user_bookings_mgmt_router.callback_query(F.data.startswith("user_cancel_booking:"))
async def handle_cancel_booking(callback: CallbackQuery, session: AsyncSession):
    """پردازش لغو نوبت توسط مشتری"""
    booking_id_raw = callback.data.split(":", maxsplit=1)[1]

    try:
        booking_id = int(booking_id_raw)
    except ValueError:
        await callback.answer("شناسه نوبت نامعتبر است.", show_alert=True)
        return

    user_id = callback.from_user.id

    # فراخوانی لایه بیزینس (با قانون حداقل ۲ ساعت قبل)
    success, reason, booking = await cancel_user_booking(
        session=session,
        booking_id=booking_id,
        user_id=user_id,
        min_hours_before=2
    )

    if not success:
        # نمایش خطای بیزینسی (مثلاً زمان گذشته یا کمتر از ۲ ساعت مانده)
        await callback.answer(reason, show_alert=True)
        return

    # ۱. ویرایش پیام برای کاربر
    jalali_date_str = format_jalali_date(booking.booking_date)
    await callback.message.edit_text(
        text=(
            f"❌ *این نوبت با موفقیت لغو شد.*\n\n"
            f"🆔 شناسه: #{booking.id}\n"
            f"✂️ خدمت: {booking.service.title}\n"
            f"📅 تاریخ: {jalali_date_str}\n"
            f"🕒 ساعت: {booking.start_time.strftime('%H:%M')}"
        ),
        parse_mode="Markdown",
        reply_markup=None
    )
    await callback.answer("نوبت شما لغو شد.")

    # ۲. ارسال نوتیفیکیشن فوری به ادمین سالن
    admin_notify_text = (
        "🔔 *اطلاعیه لغو نوبت توسط مشتری*\n\n"
        f"🆔 شناسه نوبت: #{booking.id}\n"
        f"👤 مشتری: {booking.user.full_name}\n"
        f"📞 تماس: {booking.user.phone_number or 'ثبت نشده'}\n"
        f"✂️ خدمت: {booking.service.title}\n"
        f"📅 تاریخ: {jalali_date_str}\n"
        f"🕒 ساعت: {booking.start_time.strftime('%H:%M')}\n\n"
        "⚠️ این اسلات زمانی آزاد شد و مجدداً برای رزرو در دسترس است."
    )
    
    try:
        await callback.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_notify_text,
            parse_mode="Markdown"
        )
    except Exception:
        # خطای تلگرام ادمین نباید پاسخ کاربر را مختل کند
        pass
