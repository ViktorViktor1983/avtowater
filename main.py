import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message

from config import TELEGRAM_BOT_TOKEN
from keyboards import main_menu_kb
from handlers import router as handlers_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

dp = Dispatcher()
dp.include_router(handlers_router)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я бот для проверки истории автомобилей по VIN или госномеру.\n\n"
        "Выбери нужную категорию проверки:",
        reply_markup=main_menu_kb(),
    )


async def main():
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    logging.info("Бот запущен, начинаю polling…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")
