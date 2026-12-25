from typing import Sequence
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database.models import Service, WorkingHours
from services.working_hours_service import WEEKDAYS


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


def working_hours_main_kb(hours_list: list[WorkingHours]) -> InlineKeyboardMarkup:
    """کیبورد لیست روزهای هفته همراه با وضعیت کنونی هر روز."""
    # تبدیل لیست دیتابیس به دیکشنری برای دسترسی سریع بر اساس index روز
    hours_map = {h.day_of_week: h for h in hours_list}

    buttons = []
    for day_idx, day_name in WEEKDAYS.items():
        h = hours_map.get(day_idx)
        if not h:
            status = "⚪ تنظیم نشده"
        elif h.is_day_off:
            status = "🔴 تعطیل"
        else:
            status = f"🟢 {h.start_time.strftime('%H:%M')} تا {h.end_time.strftime('%H:%M')}"

        text = f"{day_name}: {status}"
        buttons.append(
            [InlineKeyboardButton(text=text, callback_data=f"wh_day:{day_idx}")]
        )

    buttons.append(
        [
            InlineKeyboardButton(
                text="⚡ تنظیم یکسان برای همه روزها", callback_data="wh_apply_all"
            )
        ]
    )
    buttons.append(
        [InlineKeyboardButton(text="🔙 بازگشت به پنل", callback_data="wh_back_admin")]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def day_management_kb(day_idx: int, is_day_off: bool) -> InlineKeyboardMarkup:
    """کیبورد مدیریت یک روز مشخص: تغییر ساعت یا تغییر وضعیت تعطیلی."""
    toggle_text = "🟢 فعال کردن روز (کاری)" if is_day_off else "🔴 تعطیل کردن این روز"

    keyboard = [
        [
            InlineKeyboardButton(
                text="🕒 تنظیم ساعت کاری", callback_data=f"wh_set_time:{day_idx}"
            )
        ],
        [
            InlineKeyboardButton(
                text=toggle_text, callback_data=f"wh_toggle_off:{day_idx}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔙 بازگشت به روزها", callback_data="wh_manage_menu"
            )
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_admin_booking_action_kb(booking_id: int) -> InlineKeyboardMarkup:
    """کیبورد تایید یا رد رزرو برای ادمین"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ تایید نوبت", callback_data=f"booking_confirm:{booking_id}"),
                InlineKeyboardButton(text="❌ رد نوبت", callback_data=f"booking_reject:{booking_id}"),
            ]
        ]
    )


def get_booking_completion_kb(booking_id: int) -> InlineKeyboardMarkup:
    """کیبورد ثبت حضور یا عدم حضور مشتری برای ادمین"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ انجام شد", callback_data=f"booking_done:{booking_id}"),
                InlineKeyboardButton(text="❌ عدم حضور", callback_data=f"booking_noshow:{booking_id}"),
            ]
        ]
    )

