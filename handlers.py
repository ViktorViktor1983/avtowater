import html
import json

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards import (
    main_menu_kb, accidents_menu_kb, restrictions_menu_kb,
    mileage_menu_kb, owners_menu_kb, commercial_menu_kb, extra_menu_kb,
)
import avtovincod_api as api

router = Router()

class UserStates(StatesGroup):
    waiting_for_vin = State()
    choosing_block = State()


# Словарь со всеми услугами: (функция API, название, тип параметра)
CHECKS = {
    "run_accidents": (api.get_accidents, "ДТП (архив)", "vin"),
    "run_accidents_rt": (api.get_accidents_rt, "ДТП (ГИБДД)", "vin"),
    "run_score": (api.get_score, "Ограничения и розыск", "vin"),
    "run_pledge": (api.get_pledge, "Залоги ФНП", "vin"),
    "run_lawsuits": (api.get_lawsuits, "Судебные дела", "vin"),
    "run_enforcement": (api.get_enforcement, "Исполнительные производства", "vin"),
    "run_probeg": (api.get_probeg, "Пробег / ТО", "vin"),
    "run_service": (api.get_service, "Сервисная история", "vin"),
    "run_vin": (api.get_vin, "История регистрации", "vin"),
    "run_offers": (api.get_offers, "История объявлений", "vin"),
    "run_taxi": (api.get_taxi, "Такси", "vin"),
    "run_sharing": (api.get_sharing, "Каршеринг", "vin"),
    "run_lizing": (api.get_lizing, "Лизинг", "vin"),
    "run_brief": (api.get_brief, "Краткие данные", "vin"),
    "run_decode": (api.get_decode, "Расшифровка VIN", "vin"),
    "run_vin2gos": (api.get_vin2gos, "Госномер по VIN", "vin"),
    "run_gos2vin": (api.get_gos2vin, "VIN по госномеру", "plate"),
    "run_autopark": (api.get_autopark, "Номер двигателя", "vin"),
    "run_customs": (api.get_customs, "Растаможка", "vin"),
}

async def send_result(call: CallbackQuery, title: str, data: dict):
    if data.get("success") in (1, True):
        body = json.dumps(data, ensure_ascii=False, indent=2)[:3500]
        text = f"<b>{html.escape(title)}</b>\n<pre>{html.escape(body)}</pre>"
    else:
        err = data.get("error", "неизвестно")
        code = data.get("code", "—")
        text = (
            f"❌ <b>{html.escape(title)}</b>\n"
            f"Ошибка: {html.escape(str(err))}\nКод: {html.escape(str(code))}"
        )
    await call.message.edit_text(text, parse_mode="HTML")


# ---------- Ловим ввод VIN / Госномера ----------
@router.message(UserStates.waiting_for_vin)
async def process_vin(message: Message, state: FSMContext):
    user_input = message.text.strip().upper()
    
    if len(user_input) < 4:
        await message.answer("Слишком короткий запрос. Введи VIN или госномер.")
        return

    # Сохраняем VIN в память и переключаем состояние
    await state.update_data(vin=user_input)
    await state.set_state(UserStates.choosing_block)
    
    await message.answer(
        f"Авто: <b>{html.escape(user_input)}</b>\n\nВыберите блок проверки:",
        reply_markup=main_menu_kb(),
        parse_mode="HTML"
    )


# ---------- Навигация по меню ----------
@router.callback_query(F.data == "back_to_main")
async def back_to_main(call: CallbackQuery):
    await call.message.edit_text("Выбери категорию проверки:", reply_markup=main_menu_kb())

@router.callback_query(F.data == "cat_accidents")
async def cat_accidents(call: CallbackQuery):
    await call.message.edit_text("🚗 ДТП — выбери тип проверки:", reply_markup=accidents_menu_kb())

@router.callback_query(F.data == "cat_restrictions")
async def cat_restrictions(call: CallbackQuery):
    await call.message.edit_text("🔒 Ограничения и залоги:", reply_markup=restrictions_menu_kb())

@router.callback_query(F.data == "cat_mileage")
async def cat_mileage(call: CallbackQuery):
    await call.message.edit_text("📊 Пробег и ТО:", reply_markup=mileage_menu_kb())

@router.callback_query(F.data == "cat_owners")
async def cat_owners(call: CallbackQuery):
    await call.message.edit_text("👤 Владельцы и история:", reply_markup=owners_menu_kb())

@router.callback_query(F.data == "cat_commercial")
async def cat_commercial(call: CallbackQuery):
    await call.message.edit_text("🚕 Коммерческое использование:", reply_markup=commercial_menu_kb())

@router.callback_query(F.data == "cat_extra")
async def cat_extra(call: CallbackQuery):
    await call.message.edit_text("🛠 Доп. проверки:", reply_markup=extra_menu_kb())


# ---------- Универсальный обработчик всех проверок ----------
@router.callback_query(UserStates.choosing_block, F.data.startswith("run_"))
async def run_check_handler(call: CallbackQuery, state: FSMContext):
    action = call.data
    if action not in CHECKS:
        await call.answer("В разработке", show_alert=True)
        return

    func, title, param_type = CHECKS[action]
    
    # Достаем VIN из памяти
    data = await state.get_data()
    vin = data.get("vin")
    
    if not vin:
        await call.message.edit_text("❌ VIN потерян. Нажми /start и введи заново.")
        return

    await call.answer("Запрос отправлен…")
    await call.message.edit_text(f"⏳ {title}: запрашиваю данные…")
    
    try:
        # Вызываем функцию из API
        result = await func(vin)
        await send_result(call, title, result)
    except Exception as e:
        await call.message.edit_text(f"❌ {title}\nОшибка: {html.escape(str(e))}", parse_mode="HTML")


# ---------- Кнопка "Ввести заново" ----------
@router.callback_query(F.data == "reset_vin")
async def reset_vin(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(UserStates.waiting_for_vin)
    await call.message.edit_text(
        "Отправь новый VIN (17 символов) или госномер:\n\n"
        "<blockquote>Пример: X7TEST00000000001</blockquote>",
        parse_mode="HTML"
    )
