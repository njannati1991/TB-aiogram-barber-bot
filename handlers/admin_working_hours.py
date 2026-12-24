from datetime import time
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from states.admin_states import WorkingHoursStates
from services.working_hours_service import (
    get_all_working_hours,
    get_working_hours_by_day,
    set_working_hours,
    toggle_day_off,
    apply_to_all_days,
    WEEKDAYS,
)
from keyboards.admin_kb import working_hours_main_kb, day_management_kb

admin_working_hours_router = Router()


def parse_time_input(text: str) -> time | None:
    """اعتبارسنجی ورودی ساعت به فرمت HH یا HH:MM."""
    text = text.strip()
    try:
        if ":" in text:
            parts = text.split(":")
            h, m = int(parts[0]), int(parts[1])
        else:
            h, m = int(text), 0
        if 0 <= h <= 23 and 0 <= m <= 59:
            return time(hour=h, minute=m)
    except (ValueError, IndexError):
        pass
    return None


# 1. ورود به بخش مدیریت ساعات کاری از دکمه ریپلای پنل ادمین
@admin_working_hours_router.message(F.text == "🕒 مدیریت ساعات کاری")
async def show_working_hours_menu(message: Message, session: AsyncSession):
    hours = await get_all_working_hours(session)
    await message.answer(
        "🕒 **مدیریت ساعات کاری سالن**\n\n"
        "روز مورد نظر را برای تنظیم ساعت یا ثبت تعطیلی انتخاب کنید:",
        reply_markup=working_hours_main_kb(list(hours)),
        parse_mode="Markdown",
    )


# 2. بازگشت به لیست روزها (اینلاین)
@admin_working_hours_router.callback_query(F.data == "wh_manage_menu")
async def back_to_hours_menu(
    callback: CallbackQuery, session: AsyncSession, state: FSMContext
):
    await state.clear()
    hours = await get_all_working_hours(session)
    await callback.message.edit_text(
        "🕒 **مدیریت ساعات کاری سالن**\n\n"
        "روز مورد نظر را برای تنظیم ساعت یا ثبت تعطیلی انتخاب کنید:",
        reply_markup=working_hours_main_kb(list(hours)),
        parse_mode="Markdown",
    )
    await callback.answer()


# 3. بازگشت به پنل اصلی
@admin_working_hours_router.callback_query(F.data == "wh_back_admin")
async def exit_hours_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.message.answer("به منوی اصلی مدیریت بازگشتید.")
    await callback.answer()


# 4. انتخاب یک روز مشخص
@admin_working_hours_router.callback_query(F.data.startswith("wh_day:"))
async def select_day(callback: CallbackQuery, session: AsyncSession):
    day_idx = int(callback.data.split(":")[1])
    day_name = WEEKDAYS[day_idx]
    h = await get_working_hours_by_day(session, day_idx)

    status_str = "تنظیم نشده"
    is_day_off = False
    if h:
        is_day_off = h.is_day_off
        status_str = (
            "تعطیل"
            if h.is_day_off
            else f"از {h.start_time.strftime('%H:%M')} تا {h.end_time.strftime('%H:%M')}"
        )

    await callback.message.edit_text(
        f"📅 **تنظیمات روز {day_name}**\n"
        f"وضعیت فعلی: **{status_str}**\n\n"
        f"عملیات مورد نظر را انتخاب کنید:",
        reply_markup=day_management_kb(day_idx, is_day_off),
        parse_mode="Markdown",
    )
    await callback.answer()


# 5. تغییر وضعیت تعطیلی یک روز (Toggle)
@admin_working_hours_router.callback_query(F.data.startswith("wh_toggle_off:"))
async def toggle_day_status(callback: CallbackQuery, session: AsyncSession):
    day_idx = int(callback.data.split(":")[1])
    _, is_off = await toggle_day_off(session, day_idx)

    status_msg = "تعطیل شد 🔴" if is_off else "کاری شد 🟢"
    await callback.answer(f"روز {WEEKDAYS[day_idx]} {status_msg}")

    # رفرش کردن منوی همون روز
    await select_day(callback, session)


# 6. درخواست ساعت شروع
@admin_working_hours_router.callback_query(F.data.startswith("wh_set_time:"))
async def ask_start_time(
    callback: CallbackQuery, state: FSMContext, session: AsyncSession
):
    day_idx = int(callback.data.split(":")[1])
    await state.update_data(target_day=day_idx, apply_all=False)
    await state.set_state(WorkingHoursStates.waiting_for_start_time)

    await callback.message.edit_text(
        f"🕒 تنظیم ساعت کاری برای **{WEEKDAYS[day_idx]}**\n\n"
        f"ساعت **شروع کار** را ارسال کنید (مثلاً `10` یا `10:30`):",
        parse_mode="Markdown",
    )
    await callback.answer()


# 7. درخواست ساعت برای همه روزها
@admin_working_hours_router.callback_query(F.data == "wh_apply_all")
async def ask_start_time_all(callback: CallbackQuery, state: FSMContext):
    await state.update_data(apply_all=True)
    await state.set_state(WorkingHoursStates.waiting_for_start_time)

    await callback.message.edit_text(
        "⚡ **تنظیم ساعت کاری یکسان برای تمام روزها**\n\n"
        "ساعت **شروع کار** را ارسال کنید (مثلاً `10` یا `10:00`):",
        parse_mode="Markdown",
    )
    await callback.answer()


# 8. دریافت ساعت شروع
@admin_working_hours_router.message(WorkingHoursStates.waiting_for_start_time)
async def receive_start_time(message: Message, state: FSMContext):
    start_time = parse_time_input(message.text)
    if not start_time:
        await message.answer(
            "⚠️ فرمت ساعت صحیح نیست. لطفاً مجدداً ارسال کنید (مثلاً `09:30` یا `10`):"
        )
        return

    await state.update_data(start_time=start_time.strftime("%H:%M"))
    await state.set_state(WorkingHoursStates.waiting_for_end_time)
    await message.answer(
        f"ساعت شروع: `{start_time.strftime('%H:%M')}`\n\n"
        f"حالا ساعت **پایان کار** را ارسال کنید (مثلاً `22` یا `22:00`):",
        parse_mode="Markdown",
    )


# 9. دریافت ساعت پایان و ذخیره در دیتابیس
@admin_working_hours_router.message(WorkingHoursStates.waiting_for_end_time)
async def receive_end_time(
    message: Message, state: FSMContext, session: AsyncSession
):
    end_time = parse_time_input(message.text)
    if not end_time:
        await message.answer(
            "⚠️ فرمت ساعت صحیح نیست. لطفاً مجدداً ارسال کنید (مثلاً `21:30` یا `22`):"
        )
        return

    data = await state.get_data()
    start_parts = [int(p) for p in data["start_time"].split(":")]
    start_time = time(start_parts[0], start_parts[1])

    if end_time <= start_time:
        await message.answer(
            "⚠️ ساعت پایان کار باید حتماً بعد از ساعت شروع باشد! دوباره ساعت پایان را وارد کنید:"
        )
        return

    if data.get("apply_all"):
        await apply_to_all_days(session, start_time, end_time)
        msg_text = (
            f"✅ ساعت کاری تمام روزها با موفقیت روی "
            f"`{start_time.strftime('%H:%M')} تا {end_time.strftime('%H:%M')}` تنظیم شد."
        )
    else:
        day_idx = data["target_day"]
        await set_working_hours(session, day_idx, start_time, end_time)
        msg_text = (
            f"✅ ساعت کاری روز **{WEEKDAYS[day_idx]}** با موفقیت روی "
            f"`{start_time.strftime('%H:%M')} تا {end_time.strftime('%H:%M')}` تنظیم شد."
        )

    await state.clear()
    hours = await get_all_working_hours(session)
    await message.answer(
        msg_text + "\n\nلیست روزها به‌روزرسانی شد:",
        reply_markup=working_hours_main_kb(list(hours)),
        parse_mode="Markdown",
    )
