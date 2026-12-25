# handlers/admin_bookings.py

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import BookingStatus
from local_settings import ADMIN_ID
from services.booking_service import (
    update_booking_status,
    get_today_bookings,
    get_pending_bookings,
    update_booking_completion_status
)
from keyboards.admin_kb import get_admin_booking_action_kb, get_booking_completion_kb
from utils.jalali import format_jalali_date


admin_booking_router = Router()


def is_admin(callback: CallbackQuery) -> bool:
    """بررسی می‌کند callback از طرف ادمین ارسال شده باشد."""
    return callback.from_user.id == ADMIN_ID


@admin_booking_router.callback_query(
    F.data.startswith("booking_confirm:")
)
async def confirm_booking_by_admin(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    """تایید رزرو توسط ادمین."""

    if not is_admin(callback):
        await callback.answer(
            "⛔ شما اجازه انجام این عملیات را ندارید.",
            show_alert=True,
        )
        return

    booking_id_text = callback.data.split(":", maxsplit=1)[1]

    try:
        booking_id = int(booking_id_text)
    except ValueError:
        await callback.answer(
            "شناسه رزرو نامعتبر است.",
            show_alert=True,
        )
        return

    booking = await update_booking_status(
        session=session,
        booking_id=booking_id,
        new_status=BookingStatus.CONFIRMED,
    )

    if not booking:
        await callback.answer(
            "این رزرو قبلاً تعیین‌تکلیف شده یا وجود ندارد.",
            show_alert=True,
        )
        return

    await callback.message.edit_text(
        text=(
            "✅ *رزرو تایید شد*\n\n"
            f"🆔 شناسه رزرو: #{booking.id}\n"
            f"👤 مشتری: {booking.user.full_name}\n"
            f"📞 شماره تماس: {booking.user.phone_number or 'ثبت نشده'}\n"
            f"✂️ خدمت: {booking.service.title}\n"
            f"📅 تاریخ: {booking.booking_date}\n"
            f"🕒 ساعت: {booking.start_time.strftime('%H:%M')}\n"
            f"💰 مبلغ: {booking.service.price:,} تومان"
        ),
        parse_mode="Markdown",
        reply_markup=None,
    )

    await callback.bot.send_message(
        chat_id=booking.user_id,
        text=(
            "✅ نوبت شما توسط سالن تایید شد.\n\n"
            f"✂️ خدمت: {booking.service.title}\n"
            f"📅 تاریخ: {booking.booking_date}\n"
            f"🕒 ساعت: {booking.start_time.strftime('%H:%M')}\n"
            f"💰 مبلغ: {booking.service.price:,} تومان\n\n"
            "لطفاً در زمان تعیین‌شده در سالن حضور داشته باشید."
        ),
    )

    await callback.answer("نوبت با موفقیت تایید شد ✅")


@admin_booking_router.callback_query(
    F.data.startswith("booking_reject:")
)
async def reject_booking_by_admin(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    """رد رزرو توسط ادمین."""

    if not is_admin(callback):
        await callback.answer(
            "⛔ شما اجازه انجام این عملیات را ندارید.",
            show_alert=True,
        )
        return

    booking_id_text = callback.data.split(":", maxsplit=1)[1]

    try:
        booking_id = int(booking_id_text)
    except ValueError:
        await callback.answer(
            "شناسه رزرو نامعتبر است.",
            show_alert=True,
        )
        return

    booking = await update_booking_status(
        session=session,
        booking_id=booking_id,
        new_status=BookingStatus.REJECTED,
    )

    if not booking:
        await callback.answer(
            "این رزرو قبلاً تعیین‌تکلیف شده یا وجود ندارد.",
            show_alert=True,
        )
        return

    await callback.message.edit_text(
        text=(
            "❌ *رزرو رد شد*\n\n"
            f"🆔 شناسه رزرو: #{booking.id}\n"
            f"👤 مشتری: {booking.user.full_name}\n"
            f"📞 شماره تماس: {booking.user.phone_number or 'ثبت نشده'}\n"
            f"✂️ خدمت: {booking.service.title}\n"
            f"📅 تاریخ: {booking.booking_date}\n"
            f"🕒 ساعت: {booking.start_time.strftime('%H:%M')}\n"
            f"💰 مبلغ: {booking.service.price:,} تومان"
        ),
        parse_mode="Markdown",
        reply_markup=None,
    )

    await callback.bot.send_message(
        chat_id=booking.user_id,
        text=(
            "❌ متأسفانه نوبت شما توسط سالن تایید نشد.\n\n"
            f"✂️ خدمت: {booking.service.title}\n"
            f"📅 تاریخ: {booking.booking_date}\n"
            f"🕒 ساعت: {booking.start_time.strftime('%H:%M')}\n\n"
            "لطفاً برای انتخاب زمان دیگری دوباره اقدام کنید."
        ),
    )

    await callback.answer("نوبت رد شد ❌")

@admin_booking_router.message(F.text == "📅 نوبت‌های امروز", F.from_user.id == ADMIN_ID)
async def show_today_bookings(message: Message, session: AsyncSession) -> None:
    bookings = await get_today_bookings(session)
    if not bookings:
        await message.answer("📅 هیچ نوبتی برای امروز ثبت نشده است.")
        return

    for b in bookings:
        status_text = {
            BookingStatus.PENDING: "⏳ در انتظار",
            BookingStatus.CONFIRMED: "✅ تایید شده",
            BookingStatus.COMPLETED: "✨ انجام شده",
            BookingStatus.CANCELLED: "🚫 لغو شده",
            BookingStatus.NO_SHOW: "❌ عدم حضور",
            BookingStatus.REJECTED: "❌ رد شده"
        }.get(b.status, b.status)

        # استخراج نام کاربر (با fallback روی شناسه اگر نام ثبت نشده بود)
        customer_name = b.user.full_name if (b.user and b.user.full_name) else f"کاربر {b.user_id}"
        customer_phone = b.user.phone_number if (b.user and b.user.phone_number) else "ثبت نشده"

        text = (
            f"📌 نوبت شماره #{b.id}\n"
            f"👤 نام کاربر: {customer_name}\n"
            f"📞 شماره تماس: `{customer_phone}`\n"
            f"⏰ ساعت: {b.start_time.strftime('%H:%M')} الی {b.end_time.strftime('%H:%M')}\n"
            f"📌 وضعیت: {status_text}"
        )
        
        # اگر نوبت تایید شده باشد، دکمه‌های انجام شد/عدم حضور را نشان بده
        kb = get_booking_completion_kb(b.id) if b.status == BookingStatus.CONFIRMED else None
        await message.answer(text, reply_markup=kb, parse_mode="Markdown")



@admin_booking_router.message(F.text == "⏳ درخواست‌های در انتظار")
async def show_pending_bookings(message: Message, session: AsyncSession) -> None:
    """نمایش تمام رزروهایی که نیاز به تأیید یا رد ادمین دارند"""
    if message.from_user.id != ADMIN_ID:
        return

    pendings = await get_pending_bookings(session=session)

    if not pendings:
        await message.answer("⏳ در حال حاضر هیچ درخواست رزروی در انتظار بررسی نیست.")
        return

    await message.answer(f"⏳ *تعداد {len(pendings)} درخواست در انتظار تأیید:*\n", parse_mode="Markdown")

    for b in pendings:
        jalali_date = format_jalali_date(b.booking_date)
        time_str = f"{b.start_time.strftime('%H:%M')} تا {b.end_time.strftime('%H:%M')}"
        phone = b.user.phone_number or "ثبت نشده"

        card = (
            f"🆔 *کد نوبت:* #{b.id}\n"
            f"👤 *مشتری:* {b.user.full_name}\n"
            f"📞 *شماره تماس:* `{phone}`\n"
            f"✂️ *خدمت:* {b.service.title}\n"
            f"📅 *تاریخ:* {jalali_date}\n"
            f"🕒 *زمان:* {time_str}\n"
            f"💰 *مبلغ:* {b.service.price:,} تومان"
        )

        # ارسال هر درخواست به صورت کارت مجزا همراه با دکمه‌های تأیید و رد
        await message.answer(
            text=card,
            parse_mode="Markdown",
            reply_markup=get_admin_booking_action_kb(b.id)
        )
@admin_booking_router.callback_query(F.data.startswith("booking_done:"))
async def mark_booking_completed(callback: CallbackQuery, session: AsyncSession) -> None:
    booking_id = int(callback.data.split(":")[1])
    booking = await update_booking_completion_status(session, booking_id, BookingStatus.COMPLETED)
    
    if not booking:
        await callback.answer("⚠️ نوبت مورد نظر یافت نشد.", show_alert=True)
        return
    
    await callback.answer("✅ نوبت به عنوان «انجام شد» ثبت گردید.")
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.reply(f"نوبت شماره #{booking_id} به عنوان ✅ *انجام شد* ثبت شد.", parse_mode="Markdown")


@admin_booking_router.callback_query(F.data.startswith("booking_noshow:"))
async def mark_booking_noshow(callback: CallbackQuery, session: AsyncSession) -> None:
    booking_id = int(callback.data.split(":")[1])
    booking = await update_booking_completion_status(session, booking_id, BookingStatus.NO_SHOW)
    
    if not booking:
        await callback.answer("⚠️ نوبت مورد نظر یافت نشد.", show_alert=True)
        return
    
    await callback.answer("❌ عدم حضور مشتری ثبت گردید.")
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.reply(f"نوبت شماره #{booking_id} به عنوان ❌ *عدم حضور* ثبت شد.", parse_mode="Markdown")
    