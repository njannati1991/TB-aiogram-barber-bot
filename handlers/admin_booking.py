# handlers/admin_bookings.py

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import BookingStatus
from local_settings import ADMIN_ID
from services.booking_service import update_booking_status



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
