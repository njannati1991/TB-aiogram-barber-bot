from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_user_main_kb() -> ReplyKeyboardMarkup:
    """منوی اصلی برای مشتریان"""
    kb = [
        [KeyboardButton(text="💇‍♂️ رزرو نوبت جدید")],
        [KeyboardButton(text="📋 نوبت‌های من"), KeyboardButton(text="ℹ️ درباره سالن و تماس")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_admin_main_kb() -> ReplyKeyboardMarkup:
    """منوی اصلی برای ادمین / صاحب سالن"""
    kb = [
        [KeyboardButton(text="📅 نوبت‌های امروز"), KeyboardButton(text="⏳ درخواست‌های در انتظار")],
        [KeyboardButton(text="⚙️ تنظیمات ساعت کاری"), KeyboardButton(text="✂️ مدیریت سرویس‌ها")],
        [KeyboardButton(text="📍 اطلاعات سالن (آدرس/تلفن)")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
