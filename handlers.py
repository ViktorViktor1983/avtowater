import asyncio
import html
import json

from aiogram import Router, F
from aiogram.types import CallbackQuery

from keyboards import (
    main_menu_kb, accidents_menu_kb, restrictions_menu_kb,
    mileage_menu_kb, owners_menu_kb, commercial_menu_kb, extra_menu_kb,
)
import avtovincod_api as api

router = Router()

# ⚠️ Пока для теста захардкожены тестовые значения.
# Позже заменим на реальный VIN/номер, который вводит пользователь.
TEST_VIN = "X7TEST00000000001"
TEST_PLATE = "Т000ТТ00"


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


async def run_check(call: CallbackQuery, func, title: str, identifier: str):
    await call.answer("Запрос отправлен…")
    await call.message.edit_text(f"⏳ {title}: запрашиваю данные…")
    try:
        data = await asyncio.to_thread(func, identifier)
        await send_result(call, title, data)
    except Exception as e:
        await call.message.edit_text(f"❌ {title}\nОшибка: {html.escape(str(e))}", parse_mode="HTML")


# ---------- Главное меню ----------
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


# ---------- Запуск проверок ----------
@router.callback_query(F.data == "run_accidents")
async def run_accidents(call: CallbackQuery):
    await run_check(call, api.get_accidents, "ДТП (архив)", TEST_VIN)


@router.callback_query(F.data == "run_accidents_rt")
async def run_accidents_rt(call: CallbackQuery):
    await run_check(call, api.get_accidents_rt, "ДТП (ГИБДД)", TEST_VIN)


@router.callback_query(F.data == "run_score")
async def run_score(call: CallbackQuery):
    await run_check(call, api.get_score, "Ограничения и розыск", TEST_VIN)


@router.callback_query(F.data == "run_pledge")
async def run_pledge(call: CallbackQuery):
    await run_check(call, api.get_pledge, "Залоги ФНП", TEST_VIN)


@router.callback_query(F.data == "run_lawsuits")
async def run_lawsuits(call: CallbackQuery):
    await run_check(call, api.get_lawsuits, "Судебные дела", TEST_VIN)


@router.callback_query(F.data == "run_enforcement")
async def run_enforcement(call: CallbackQuery):
    await run_check(call, api.get_enforcement, "Исполнительные производства", TEST_VIN)


@router.callback_query(F.data == "run_probeg")
async def run_probeg(call: CallbackQuery):
    await run_check(call, api.get_probeg, "Пробег / ТО", TEST_VIN)


@router.callback_query(F.data == "run_service")
async def run_service(call: CallbackQuery):
    await run_check(call, api.get_service, "Сервисная история", TEST_VIN)


@router.callback_query(F.data == "run_vin")
async def run_vin(call: CallbackQuery):
    await run_check(call, api.get_vin, "История регистрации", TEST_VIN)


@router.callback_query(F.data == "run_offers")
async def run_offers(call: CallbackQuery):
    await run_check(call, api.get_offers, "История объявлений", TEST_VIN)


@router.callback_query(F.data == "run_taxi")
async def run_taxi(call: CallbackQuery):
    await run_check(call, api.get_taxi, "Такси", TEST_VIN)


@router.callback_query(F.data == "run_sharing")
async def run_sharing(call: CallbackQuery):
    await run_check(call, api.get_sharing, "Каршеринг", TEST_VIN)


@router.callback_query(F.data == "run_lizing")
async def run_lizing(call: CallbackQuery):
    await run_check(call, api.get_lizing, "Лизинг", TEST_VIN)


@router.callback_query(F.data == "run_brief")
async def run_brief(call: CallbackQuery):
    await run_check(call, api.get_brief, "Краткие данные", TEST_VIN)


@router.callback_query(F.data == "run_decode")
async def run_decode(call: CallbackQuery):
    await run_check(call, api.get_decode, "Расшифровка VIN", TEST_VIN)


@router.callback_query(F.data == "run_vin2gos")
async def run_vin2gos(call: CallbackQuery):
    await run_check(call, api.get_vin2gos, "Госномер по VIN", TEST_VIN)


@router.callback_query(F.data == "run_gos2vin")
async def run_gos2vin(call: CallbackQuery):
    await run_check(call, api.get_gos2vin, "VIN по госномеру", TEST_PLATE)


@router.callback_query(F.data == "run_autopark")
async def run_autopark(call: CallbackQuery):
    await run_check(call, api.get_autopark, "Номер двигателя", TEST_VIN)


@router.callback_query(F.data == "run_customs")
async def run_customs(call: CallbackQuery):
    await run_check(call, api.get_customs, "Растаможка", TEST_VIN)
