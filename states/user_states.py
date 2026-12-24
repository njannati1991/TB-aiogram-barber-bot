# states/user_states.py
from aiogram.fsm.state import State, StatesGroup


class UserBookingStates(StatesGroup):
    waiting_for_service = State()  # انتخاب سرویس
    waiting_for_date = State()  # انتخاب تاریخ (روز)
    waiting_for_slot = State()  # انتخاب اسلات ساعت
    waiting_for_phone = State()  # دریافت شماره تلفن (در صورت نبود در دیتابیس)
    waiting_for_confirmation = State()  # تایید نهایی کاربر
