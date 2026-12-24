from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_profile_kb(has_profile: bool) -> InlineKeyboardMarkup:
    """کیبورد مدیریت مشخصات سالن"""
    text = "✏️ ویرایش اطلاعات" if has_profile else "➕ ثبت اطلاعات سالن"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data="edit_salon_profile")]
        ]
    )
