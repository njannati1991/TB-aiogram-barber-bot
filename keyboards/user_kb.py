# keyboards/user_kb.py
from datetime import date, timedelta, time
from typing import Sequence
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from database.models import Service
from utils.jalali import format_jalali_date



def get_services_kb(services: Sequence[Service]) -> InlineKeyboardMarkup:
    """لیست خدمات جهت انتخاب توسط کاربر"""
    buttons = []
    for s in services:
        btn_text = f"{s.title} ({s.duration_minutes} دقیقه) - {s.price:,} تومان"
        buttons.append(
            [InlineKeyboardButton(text=btn_text, callback_data=f"book_service:{s.id}")]
        )
    buttons.append([InlineKeyboardButton(text="❌ انصراف", callback_data="cancel_booking")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_days_kb(days_count: int = 7) -> InlineKeyboardMarkup:
    """نمایش روزهای قابل رزرو از امروز تا چند روز آینده به صورت جلالی"""
    buttons = []
    today = date.today()

    for i in range(days_count):
        target_date = today + timedelta(days=i)
        jalali_label = format_jalali_date(target_date)
        if i == 0:
            jalali_label = f"امروز ({jalali_label})"
        elif i == 1:
            jalali_label = f"فردا ({jalali_label})"

        buttons.append(
            [
                InlineKeyboardButton(
                    text=jalali_label,
                    callback_data=f"book_date:{target_date.isoformat()}",
                )
            ]
        )

    buttons.append([InlineKeyboardButton(text="🔙 بازگشت به خدمات", callback_data="back_to_services")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_slots_kb(slots: list[time]) -> InlineKeyboardMarkup:
    """نمایش ساعت‌های خالی به شکل دکمه‌های ماتریسی"""
    buttons = []
    row = []

    for slot in slots:
        time_str = slot.strftime("%H:%M")
        row.append(
            InlineKeyboardButton(text=time_str, callback_data=f"book_slot:{time_str}")
        )
        if len(row) == 3:  # ۳ دکمه در هر سطر
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    buttons.append([InlineKeyboardButton(text="🔙 تغییر تاریخ", callback_data="back_to_dates")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_request_phone_kb() -> ReplyKeyboardMarkup:
    """درخواست ارسال شماره موبایل کاربر"""
    kb = [
        [KeyboardButton(text="📱 ارسال شماره تلفن من", request_contact=True)],
        [KeyboardButton(text="❌ انصراف")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True, one_time_keyboard=True)


def get_booking_confirm_kb() -> InlineKeyboardMarkup:
    """دکمه تایید نهایی یا لغو درخواست رزرو"""
    buttons = [
        [
            InlineKeyboardButton(text="✅ تایید و ارسال درخواست", callback_data="confirm_booking_final"),
            InlineKeyboardButton(text="❌ لغو", callback_data="cancel_booking"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_cancel_booking_kb(booking_id: int) -> InlineKeyboardMarkup:
    """دکمه لغو نوبت برای کاربر"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❌ لغو این نوبت",
                    callback_data=f"user_cancel_booking:{booking_id}"
                )
            ]
        ]
    )

