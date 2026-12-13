from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards import CHECKS, selection_keyboard
from avtovincod_api import call_avc

router = Router()

class CarCheck(StatesGroup):
    waiting_id = State()
    choosing = State()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await message.answer(
        "Привет! Отправь VIN (17 символов) или госномер — покажу, что можно проверить."
    )
    await state.set_state(CarCheck.waiting_id)

@router.message(CarCheck.waiting_id)
async def process_id(message: Message, state: FSMContext):
    text = (message.text or "").strip().upper()
    if len(text) == 17:
        id_type = "vin"
    elif 6 <= len(text) <= 9:
        id_type = "plate"
    else:
        await message.answer("Нужен VIN (17 символов) или госномер (6–9 символов).")
        return
    await state.update_data(identifier=text, id_type=id_type, selected=[])
    await message.answer(
        f"Авто: `{text}`\nВыберите блоки:",
        reply_markup=selection_keyboard(set()),
        parse_mode="Markdown",
    )
    await state.set_state(CarCheck.choosing)

@router.callback_query(F.data.startswith("toggle:"), CarCheck.choosing)
async def toggle_check(cb: CallbackQuery, state: FSMContext):
    key = cb.data.split(":", 1)[1]
    data = await state.get_data()
    selected = set(data.get("selected", []))
    if key in selected:
        selected.discard(key)
    else:
        selected.add(key)
    await state.update_data(selected=list(selected))
    await cb.message.edit_reply_markup(reply_markup=selection_keyboard(selected))
    await cb.answer()

@router.callback_query(F.data == "reset", CarCheck.choosing)
async def reset_selection(cb: CallbackQuery, state: FSMContext):
    await state.update_data(selected=[])
    await cb.message.edit_reply_markup(reply_markup=selection_keyboard(set()))
    await cb.answer("Сброшено")

@router.callback_query(F.data == "generate", CarCheck.choosing)
async def generate(cb: CallbackQuery, state: FSMContext):
    await cb.answer()
    data = await state.get_data()
    identifier = data["identifier"]
    id_type = data["id_type"]
    selected = data.get("selected", [])

    if not selected:
        await cb.message.answer("Выберите хотя бы один блок.")
        return

    await cb.message.edit_text("Формирую отчёт...")

    total_price = sum(CHECKS[k]["price"] for k in selected)
    report = f"📄 **Отчёт по {id_type}: {identifier}**\n\n"

    for key in selected:
        info = CHECKS[key]
        result = await call_avc(info["method"], {id_type: identifier})
        report += f"**{info['label']}** ({info['price']} ₽)\n"
        if result.get("success") == 1:
            # Компактно выводим первые поля ответа
            fields = [f"{k}: {v}" for k, v in result.items()
                      if k not in ("success", "query", "billing", "testMode") and v not in (None, "", [])]
            report += "\n".join(fields[:10]) if fields else "Данных нет."
        else:
            report += f"⚠️ Ошибка: {result.get('error', 'неизвестно')}"
        report += "\n\n"

    report += f"💰 Итого: {total_price:.2f} ₽"
    await cb.message.answer(report, parse_mode="Markdown")
    await state.clear()
