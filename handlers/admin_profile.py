from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from states.admin_states import SalonProfileStates
from services.business_service import get_business_profile, save_or_update_profile
from keyboards.admin_kb import get_profile_kb

admin_profile_router = Router()


# ۱. نمایش اطلاعات سالن یا درخواست ثبت اولیه
@admin_profile_router.message(F.text == "📍 اطلاعات سالن (آدرس/تلفن)")
async def show_salon_profile(message: types.Message, session: AsyncSession):
    profile = await get_business_profile(session)

    if profile:
        text = (
            f"🏢 <b>مشخصات ثبت‌شده سالن:</b>\n\n"
            f"🔹 <b>نام سالن:</b> {profile.name}\n"
            f"📞 <b>شماره تماس:</b> {profile.phone}\n"
            f"📍 <b>آدرس:</b> {profile.address}"
        )
        await message.answer(text, reply_markup=get_profile_kb(has_profile=True))
    else:
        await message.answer(
            "⚠️ هنوز اطلاعاتی برای سالن ثبت نشده است.\nجهت ثبت روی دکمه زیر کلیک کنید:",
            reply_markup=get_profile_kb(has_profile=False)
        )


# ۲. شروع FSM با زدن دکمه شیشه‌ای
@admin_profile_router.callback_query(F.data == "edit_salon_profile")
async def start_profile_fsm(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("لطفاً <b>نام سالن</b> را وارد کنید:")
    await state.set_state(SalonProfileStates.waiting_for_name)
    await callback.answer()


# ۳. دریافت نام سالن -> درخواست تلفن
@admin_profile_router.message(SalonProfileStates.waiting_for_name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer("عالیه! حالا <b>شماره تماس سالن</b> را وارد کنید (مثال: 09123456789 یا 021...):")
    await state.set_state(SalonProfileStates.waiting_for_phone)


# ۴. دریافت تلفن -> درخواست آدرس
@admin_profile_router.message(SalonProfileStates.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.text.strip())
    await message.answer("مرحله آخر: لطفاً <b>آدرس دقیق سالن</b> را وارد کنید:")
    await state.set_state(SalonProfileStates.waiting_for_address)


# ۵. دریافت آدرس -> ذخیره در دیتابیس با لایه سرویس و بستن FSM
@admin_profile_router.message(SalonProfileStates.waiting_for_address)
async def process_address(message: types.Message, state: FSMContext, session: AsyncSession):
    address = message.text.strip()
    data = await state.get_data()

    profile = await save_or_update_profile(
        session=session,
        name=data["name"],
        phone=data["phone"],
        address=address
    )
    await state.clear()

    await message.answer(
        f"✅ <b>مشخصات سالن با موفقیت ذخیره شد!</b>\n\n"
        f"🔹 <b>نام:</b> {profile.name}\n"
        f"📞 <b>تماس:</b> {profile.phone}\n"
        f"📍 <b>آدرس:</b> {profile.address}"
    )
