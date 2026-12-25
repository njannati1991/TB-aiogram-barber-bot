import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from local_settings import BOT_TOKEN
from database.session import engine, async_session_maker
from database.base import Base
from middlewares.db import DbSessionMiddleware
from handlers.admin_profile import admin_profile_router
from handlers.admin_services import admin_services_router
from handlers.admin_working_hours import admin_working_hours_router
from handlers.admin_booking import admin_booking_router
from handlers.user_booking import user_booking_router
from handlers.user_bookings_management import user_bookings_mgmt_router
from handlers.start import start_router





# تنظیم لاگر برای دیدن اتفاقات
logging.basicConfig(level=logging.INFO)

async def main():
    # ۱. ساخت جداول در دیتابیس (اگر هنوز ساخته نشدن)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # ۲. راه‌اندازی بات و دیسپچر
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    # ۳. ثبت میدل‌ور دیتابیس روی تمام پیام‌ها
    dp.update.middleware(DbSessionMiddleware(session_pool=async_session_maker))

    # ۴. رجیستر کردن روترها
    dp.include_router(admin_profile_router)
    dp.include_router(admin_services_router)
    dp.include_router(admin_booking_router)
    dp.include_router(admin_working_hours_router)

    dp.include_router(user_booking_router)
    dp.include_router(user_bookings_mgmt_router)

    dp.include_router(start_router)

    # ۵. حذف وب‌هوک‌های قبلی و شروع Polling
    await bot.delete_webhook(drop_pending_updates=True)
    print("🚀🚀🚀🚀🚀 Start 🚀🚀🚀🚀🚀")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("🛑 ربات متوقف شد.")