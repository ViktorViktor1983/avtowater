import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import TELEGRAM_BOT_TOKEN
from handlers import router as handlers_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

class UserStates(StatesGroup):
    waiting_for_vin = State()
    choosing_block = State()

dp = Dispatcher()
dp.include_router(handlers_router)


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(UserStates.waiting_for_vin)
    
    # <blockquote> делает текст серым с полоской в Telegram
    text = (
        "Привет! Я бот для проверки истории автомобилей.\n\n"
        "Отправь VIN (17 символов) или госномер, и я покажу, что можно проверить.\n\n"
        "<blockquote>Пример: X7TEST00000000001</blockquote>"
    )
    await message.answer(text, parse_mode="HTML")


async def main():
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    logging.info("Бот запущен, начинаю polling…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")
