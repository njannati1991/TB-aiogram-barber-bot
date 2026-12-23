from aiogram import Router, types
from aiogram.filters import CommandStart
from sqlalchemy.ext.asyncio import AsyncSession

from services.user_service import get_or_create_user
from keyboards.main_kb import get_user_main_kb, get_admin_main_kb

start_router = Router()


@start_router.message(CommandStart())
async def cmd_start(message: types.Message, session: AsyncSession):
    user = await get_or_create_user(
        session=session,
        telegram_id=message.from_user.id,
        full_name=message.from_user.full_name or "مشتری گرامی"
    )

    if user.is_admin:
        await message.answer(
            f"سلام رئیس! 👋\nخوش آمدید. پنل مدیریت سالن در اختیار شماست:",
            reply_markup=get_admin_main_kb()
        )
    else:
        await message.answer(
            f"سلام {user.full_name} عزیز! 🌸\nبه سیستم نوبت‌دهی آنلاین خوش آمدید.\nجهت ثبت نوبت از منوی زیر استفاده کنید:",
            reply_markup=get_user_main_kb()
        )
