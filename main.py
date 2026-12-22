import asyncio
from local_settings import BOT_TOKEN

from aiogram import Bot, Dispatcher




async def main():

    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()

    
    await bot.delete_webhook(drop_pending_updates=True)
    print("********** Start **********")

    await dp.start_polling(bot)
    print("********** Stop **********")




if __name__ == "__main__":
    asyncio.run(main())