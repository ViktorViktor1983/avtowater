import html
import asyncio

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest

from keyboards import cart_menu_kb, SERVICES
import avtovincod_api as api

router = Router()

class UserStates(StatesGroup):
    waiting_for_vin = State()
    choosing_blocks = State()


# ============ ФОРМАТТЕРЫ (Превращаем JSON в текст) ============

def format_brief(data):
    res = data.get("response", {})
    if not res: return "🚗 <b>Краткие данные</b>\nДанные не найдены."
    return (
        f"🚗 <b>Краткие данные</b>\n"
        f"Марка: {res.get('mark_model', '—')}\n"
        f"Год: {res.get('year', '—')}\n"
        f"Двигатель: {res.get('engine_vol', '—')}, {res.get('horsepower', '—')}, {res.get('engine_type', '—')}\n"
        f"Руль: {res.get('wheel_type', '—')}\n"
    )

def format_accidents(data):
    found = data.get("found", 0)
    if not found: return "🚗 <b>ДТП (Архив)</b>\nДТП не найдены."
    
    text = f"🚗 <b>ДТП (Архив)</b>\nНайдено случаев: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"📅 {rec.get('date', '—')} | {rec.get('type', '—')}\n"
            f"📍 {rec.get('region', '—')}\n"
            f"🚘 {rec.get('brand', '')} {rec.get('model', '')}\n"
            f"💥 {rec.get('damageState', '—')}\n\n"
        )
    return text

def format_probeg(data):
    found = data.get("found", 0)
    if not found: return "📊 <b>Пробег/ТО</b>\nДанные не найдены."
    
    text = f"📊 <b>Пробег/ТО</b>\nЗаписей: {found}\n\n"
    for rec in data.get("records", []):
        mileage = rec.get('car_mileage', '—')
        date = rec.get('date_of_diagnosis', '—')
        text += f"📅 {date} — {mileage} км\n"
    return text

def format_offers(data):
    found = data.get("found", 0)
    if not found: return "📢 <b>История объявлений</b>\nОбъявлений не найдено."
    
    text = f"📢 <b>История объявлений</b>\nНайдено: {found}\n\n"
    for rec in data.get("records", []):
        price = f"{rec.get('price', 0):,} ₽".replace(",", " ")
        mileage = f"{rec.get('mileage', 0):,} км".replace(",", " ")
        text += (
            f"📅 {rec.get('date', '—')}\n"
            f"💰 Цена: {price}\n"
            f"🛣 Пробег: {mileage}\n"
            f"🏙 Город: {rec.get('city', '—')}\n"
            f"🔗 <a href='{rec.get('url', '#')}'>Ссылка</a>\n\n"
        )
    return text

def format_owners(data):
    rec = data.get("record", {})
    if not rec: return "👤 <b>Владельцы</b>\nДанные не найдены."
    
    text = (
        f"👤 <b>Владельцы</b>\n"
        f"Модель: {rec.get('model', '—')}, {rec.get('color', '—')}\n"
        f"Год: {rec.get('year', '—')}\n\n"
        f"Периоды владения:\n"
    )
    for period in rec.get("ownershipPeriods", []):
        start = period.get('from', '—')
        end = period.get('to', 'н.в.')
        ptype = period.get('personType', '—')
        text += f"• {start} — {end} ({ptype})\n"
    return text

def format_pledge(data):
    found = data.get("found", 0)
    if not found: return "🔒 <b>Залоги ФНП</b>\nЗалогов не найдено."
    
    text = f"🔒 <b>Залоги ФНП</b>\nНайдено: {found}\n\n"
    for rec in data.get("records", []):
        # Безопасное извлечение данных залогодержателя (может быть словарь или список)
        pledgee = rec.get('pledgee') or rec.get('pledgees') or {}
        if isinstance(pledgee, list):
            pledgee_name = pledgee[0].get('name', '—') if len(pledgee) > 0 else '—'
        else:
            pledgee_name = pledgee.get('name', '—')

        text += (
            f"📅 {rec.get('register_date', '—')}\n"
            f"Статус: {rec.get('status', '—')}\n"
            f"Залогодержатель: {pledgee_name}\n\n"
        )
    return text

def format_decode(data):
    variants = data.get("variants", [])
    if not variants: return "🔍 <b>Расшифровка VIN</b>\nДанные не найдены."
    
    var = variants[0]
    years = var.get('years', {})
    year_str = f"{years.get('start', '—')} - {years.get('finish', 'н.в.')}" if years.get('start') else '—'
    
    return (
        f"🔍 <b>Расшифровка VIN</b>\n"
        f"Марка: {var.get('brand', '—')}\n"
        f"Модель: {var.get('model', '—')}\n"
        f"Года: {year_str}\n"
        f"Кузов: {var.get('bodyName', '—')}\n"
        f"Двигатель: {var.get('modification', '—')}\n"
        f"Привод: {var.get('drive', '—')}\n"
    )

def format_score(data):
    rec = data.get("record", {})
    if not rec: return "🔒 <b>Ограничения</b>\nДанные не найдены."
    
    text = (
        f"🔒 <b>Ограничения</b>\n"
        f"Статус: {rec.get('recordStatus', '—')}\n"
        f"Последнее действие: {rec.get('lastRegAction', '—')}\n"
    )
    periods = rec.get('ownershipPeriods', [])
    if periods:
        text += "\nПериоды владения:\n"
        for p in periods:
            text += f"• {p.get('from', '—')} — {p.get('to', 'н.в.')} ({p.get('personType', '—')})\n"
    return text

def format_default(title, data):
    if data.get("success") == 1:
        return f"✅ <b>{title}</b>\nДанные получены успешно, но детальный вывод для этого блока пока в разработке."
    return f"❌ <b>{title}</b>\nОшибка: {data.get('error', '—')}"


FORMATTERS = {
    "brief": format_brief,
    "accidents": format_accidents,
    "probeg": format_probeg,
    "offers": format_offers,
    "owners": format_owners,
    "pledge": format_pledge,
    "decode": format_decode,
    "score": format_score,
}


# ============ ЛОГИКА БОТА ============

@router.message(UserStates.waiting_for_vin)
async def process_vin(message: Message, state: FSMContext):
    user_input = message.text.strip().upper()
    if len(user_input) < 4:
        await message.answer("Слишком короткий запрос. Введи VIN или госномер.")
        return

    await state.update_data(vin=user_input, selected=[])
    await state.set_state(UserStates.choosing_blocks)
    
    text = (
        f"Авто: <b>{html.escape(user_input)}</b>\n\n"
        f"Выберите нужные блоки (можно несколько), затем нажмите «Сформировать отчёт»:"
    )
    await message.answer(text, reply_markup=cart_menu_kb([]), parse_mode="HTML")


@router.callback_query(UserStates.choosing_blocks, F.data.startswith("toggle_"))
async def toggle_service(call: CallbackQuery, state: FSMContext):
    service_key = call.data.replace("toggle_", "")
    
    data = await state.get_data()
    selected = data.get("selected", [])
    
    if service_key in selected:
        selected.remove(service_key)
    else:
        selected.append(service_key)
        
    await state.update_data(selected=selected)
    await call.message.edit_reply_markup(reply_markup=cart_menu_kb(selected))
    await call.answer()


@router.callback_query(F.data == "reset_cart")
async def reset_cart(call: CallbackQuery, state: FSMContext):
    await state.update_data(selected=[])
    await call.message.edit_reply_markup(reply_markup=cart_menu_kb([]))
    await call.answer("Выбор сброшен")


@router.callback_query(F.data == "reset_vin")
async def reset_vin(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(UserStates.waiting_for_vin)
    await call.message.edit_text(
        "Отправь новый VIN (17 символов) или госномер:\n\n"
        "<blockquote>Пример: X7TEST00000000001</blockquote>",
        parse_mode="HTML"
    )


@router.callback_query(F.data == "generate_report")
async def generate_report(call: CallbackQuery, state: FSMContext):
    await call.answer() # Мгновенно убираем часики с кнопки
    
    data = await state.get_data()
    vin = data.get("vin")
    selected = data.get("selected", [])
    
    if not selected:
        await call.answer("Выберите хотя бы один блок!", show_alert=True)
        return

    await call.message.edit_text("⏳ Запрашиваю данные и формирую отчёт. Это может занять до 2 минут (если выбраны тяжелые блоки)...")
    
    total_price = sum(SERVICES[item][1] for item in selected)
    
    report_text = f"📄 <b>ОТЧЁТ ПО АВТО: {html.escape(vin)}</b>\n"
    report_text += f"Выбрано услуг: {len(selected)}\n"
    report_text += f"Стоимость: {total_price:.2f} ₽\n"
    report_text += "────────────────────\n\n"

    for item in selected:
        name, price, method_name = SERVICES[item]
        func = getattr(api, method_name)
        
        try:
            res = await func(vin)
            
            if item in FORMATTERS:
                block_text = FORMATTERS[item](res)
            else:
                block_text = format_default(name, res)
                
            report_text += block_text + "\n────────────────────\n\n"
            
        except Exception as e:
            report_text += f"❌ <b>{name}</b>\nОшибка: {str(e)}\n\n────────────────────\n\n"

    # --- БЕЗОПАСНАЯ ОТПРАВКА (Защита от лимита в 4096 символов) ---
    if len(report_text) <= 4000:
        try:
            await call.message.edit_text(report_text, parse_mode="HTML", disable_web_page_preview=True)
        except TelegramBadRequest:
            # Если текст все равно не влез, отправляем без HTML тегов
            await call.message.edit_text(report_text.replace("<b>", "").replace("</b>", ""), disable_web_page_preview=True)
    else:
        # Если текст огромный, режем его по разделителям и отправляем частями
        chunks = report_text.split("────────────────────\n\n")
        current_msg = ""
        is_first_message = True

        for chunk in chunks:
            # Оставляем запас в 500 символов
            if len(current_msg) + len(chunk) < 3500:
                current_msg += chunk + "────────────────────\n\n"
            else:
                # Отправляем накопленный кусок
                if is_first_message:
                    await call.message.edit_text(current_msg, parse_mode="HTML", disable_web_page_preview=True)
                    is_first_message = False
                else:
                    await call.message.answer(current_msg, parse_mode="HTML", disable_web_page_preview=True)
                current_msg = chunk + "────────────────────\n\n"

        if current_msg:
            if is_first_message:
                await call.message.edit_text(current_msg, parse_mode="HTML", disable_web_page_preview=True)
            else:
                await call.message.answer(current_msg, parse_mode="HTML", disable_web_page_preview=True)

    # В конце отправляем меню заново отдельным сообщением
    await call.message.answer("Можете изменить выбор и сформировать новый отчёт:", reply_markup=cart_menu_kb(selected))
