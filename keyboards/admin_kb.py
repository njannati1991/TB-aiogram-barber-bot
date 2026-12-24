from typing import Sequence
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database.models import Service


def get_profile_kb(has_profile: bool) -> InlineKeyboardMarkup:
    """کیبورد مدیریت مشخصات سالن"""
    text = "✏️ ویرایش اطلاعات" if has_profile else "➕ ثبت اطلاعات سالن"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data="edit_salon_profile")]
        ]
    )



def get_services_menu_kb() -> InlineKeyboardMarkup:
    """منوی اصلی مدیریت سرویس‌ها"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ افزودن سرویس جدید", callback_data="admin_service_add")],
            [InlineKeyboardButton(text="📋 لیست و ویرایش سرویس‌ها", callback_data="admin_service_list")]
        ]
    )


def get_services_list_kb(services: Sequence[Service]) -> InlineKeyboardMarkup:
    """لیست سرویس‌ها برای انتخاب جهت ویرایش"""
    buttons = []
    for s in services:
        # روی هر دکمه اسم سرویس و قیمتش نشون داده میشه
        text = f"{s.title} ({s.price:,} تومان)"
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"srv_edit_{s.id}")])
    
    buttons.append([InlineKeyboardButton(text="➕ افزودن سرویس جدید", callback_data="admin_service_add")])
    buttons.append([InlineKeyboardButton(text="🔙 بازگشت به منوی سرویس‌ها", callback_data="admin_service_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_service_actions_kb(service_id: int) -> InlineKeyboardMarkup:
    """عملیات روی یک سرویس مشخص"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💰 ویرایش قیمت", callback_data=f"srv_change_price_{service_id}")],
            [InlineKeyboardButton(text="🔙 بازگشت به لیست", callback_data="admin_service_list")]
        ]
    )


def get_after_create_service_kb() -> InlineKeyboardMarkup:
    """کیبورد بعد از ثبت موفق سرویس"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ ثبت یک سرویس دیگر", callback_data="admin_service_add")],
            [InlineKeyboardButton(text="📋 مشاهده لیست سرویس‌ها", callback_data="admin_service_list")]
        ]
    )
