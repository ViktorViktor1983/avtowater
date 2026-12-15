import html
import json

from aiogram import Router, F, Bot
from aiogram.types import (
    CallbackQuery, Message, PreCheckoutQuery, LabeledPrice,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest

from keyboards import cart_menu_kb, payment_methods_kb, SERVICES
import avtovincod_api as api

router = Router()

ADMIN_IDS = {6095682277, 922299707}

class UserStates(StatesGroup):
    waiting_for_vin = State()
    choosing_blocks = State()
    waiting_for_payment = State()


def after_report_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Старт — проверить другой VIN", callback_data="reset_vin")]
    ])


# ============ ФОРМАТТЕРЫ ============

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
    if not found: return "🚗 <b>ДТП</b>\nДТП не найдены."
    text = f"🚗 <b>ДТП</b>\nНайдено случаев: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"📅 {rec.get('date', '—')} | {rec.get('type', '—')}\n"
            f"📍 {rec.get('region', '—')}\n"
            f"🚘 {rec.get('brand', '')} {rec.get('model', '')}\n"
            f"💥 {rec.get('damageState', '—')}\n\n"
        )
    return text

def format_hidden(data):
    found = data.get("found", 0)
    records = data.get("records") or data.get("items") or []
    if not found and not records:
        return "🛠 <b>Скрытые повреждения</b>\nСкрытых повреждений не найдено."
    text = f"🛠 <b>Скрытые повреждения</b>\nНайдено: {found or len(records)}\n\n"
    for rec in records:
        if isinstance(rec, dict):
            date = rec.get("date") or rec.get("dateOfDamage") or "—"
            desc = rec.get("description") or rec.get("damage") or rec.get("type") or "—"
            amount = rec.get("amount") or rec.get("cost") or rec.get("repairCost")
            text += f"📅 {date}\n📝 {desc}\n"
            if amount: text += f"💰 {amount} ₽\n"
            text += "\n"
        else:
            text += f"• {html.escape(str(rec))}\n"
    return text

def format_europrotocol(data):
    found = data.get("found", 0)
    records = data.get("records") or data.get("items") or []
    if not found and not records:
        return "📄 <b>Европротокол</b>\nЗаписей не найдено."
    text = f"📄 <b>Европротокол</b>\nНайдено: {found or len(records)}\n\n"
    for rec in records:
        text += (
            f"📅 {rec.get('date', '—')}\n"
            f"📍 {rec.get('region') or rec.get('place') or '—'}\n"
            f"🚘 {rec.get('brand', '')} {rec.get('model', '')}\n"
            f"💥 {rec.get('damage') or rec.get('type') or '—'}\n\n"
        )
    return text

def format_elpts(data):
    rec = data.get("record") or data.get("response") or data
    if not rec or (isinstance(rec, dict) and not rec.get("vin") and not data.get("found")):
        return "📘 <b>Электронный ПТС</b>\nДанные не найдены."
    return (
        f"📘 <b>Электронный ПТС</b>\n"
        f"VIN: {rec.get('vin', '—')}\n"
        f"Номер ЭПТС: {rec.get('ptsNumber') or rec.get('number') or '—'}\n"
        f"Дата: {rec.get('date') or rec.get('issueDate') or '—'}\n"
        f"Модель: {rec.get('model', '—')} ({rec.get('year', '—')})\n"
        f"Статус: {rec.get('status', '—')}\n"
    )

def format_osago(data):
    found = data.get("found", 0)
    rec = data.get("record") or {}
    records = data.get("records") or ([rec] if rec else [])
    if not found and not records:
        return "🛡 <b>Полис ОСАГО</b>\nДействующих полисов не найдено."
    text = f"🛡 <b>Полис ОСАГО</b>\nНайдено: {found or len(records)}\n\n"
    for r in records:
        text += (
            f"🏢 Страховая: {r.get('insurer') or r.get('company') or '—'}\n"
            f"📄 Полис: {r.get('policyNumber') or r.get('number') or '—'}\n"
            f"📅 Период: {r.get('dateFrom') or r.get('date') or '—'} — {r.get('dateTo') or '—'}\n"
            f"📌 Статус: {r.get('status') or '—'}\n\n"
        )
    return text

def format_osago_history(data):
    found = data.get("found", 0)
    records = data.get("records") or data.get("items") or []
    if not found and not records:
        return "📚 <b>История ОСАГО</b>\nЗаписей не найдено."
    text = f"📚 <b>История ОСАГО</b>\nНайдено: {found or len(records)}\n\n"
    for r in records:
        text += (
            f"🏢 {r.get('insurer') or r.get('company') or '—'}\n"
            f"📄 {r.get('policyNumber') or r.get('number') or '—'}\n"
            f"📅 {r.get('dateFrom') or r.get('date') or '—'} — {r.get('dateTo') or '—'}\n\n"
        )
    return text

def format_nomerogram(data):
    found = data.get("found", 0)
    records = data.get("records") or data.get("photos") or []
    if not found and not records:
        return "📸 <b>Фото авто (Номерограм)</b>\nФотографий не найдено."
    text = f"📸 <b>Фото авто (Номерограм)</b>\nНайдено: {found or len(records)}\n\n"
    for r in records:
        text += (
            f"📅 {r.get('date', '—')}\n"
            f"📍 {r.get('address') or r.get('place') or '—'}\n"
        )
        url = r.get('url') or r.get('photo') or r.get('link')
        if url:
            text += f"🔗 <a href='{url}'>Фото</a>\n"
        text += "\n"
    return text

def format_fines(data):
    found = data.get("found", 0)
    records = data.get("records") or data.get("fines") or []
    if not found and not records:
        return "🚨 <b>Штрафы ГИБДД</b>\nШтрафов не найдено."
    text = f"🚨 <b>Штрафы ГИБДД</b>\nНайдено: {found or len(records)}\n\n"
    for r in records:
        text += (
            f"📅 {r.get('date', '—')}\n"
            f"💰 Сумма: {r.get('amount') or r.get('sum') or '—'} ₽\n"
            f"📝 {r.get('article') or r.get('description') or '—'}\n"
            f"📍 {r.get('place') or r.get('address') or '—'}\n"
            f"📌 Статус: {r.get('status') or '—'}\n\n"
        )
    return text

def format_gibdd_archive(data):
    rec = data.get("record") or {}
    if not rec and not data.get("records"):
        return "📜 <b>Архив ГИБДД</b>\nДанные не найдены."
    text = (
        f"📜 <b>Архив ГИБДД</b>\n"
        f"Модель: {rec.get('model', '—')}\n"
        f"Год: {rec.get('year', '—')}\n"
    )
    periods = rec.get("ownershipPeriods") or rec.get("periods") or []
    if periods:
        text += "\nПериоды регистрации:\n"
        for p in periods:
            end = p.get('to') or 'н.в.'
            text += f"• {p.get('from', '—')} — {end} ({p.get('personType', '—')})\n"
    return text

def format_probeg(data):
    found = data.get("found", 0)
    if not found: return "📊 <b>Пробег/ТО</b>\nДанные не найдены."
    text = f"📊 <b>Пробег/ТО</b>\nЗаписей: {found}\n\n"
    for rec in data.get("records", []):
        text += f"📅 {rec.get('date_of_diagnosis', '—')} — {rec.get('car_mileage', '—')} км\n"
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
        f"Год: {rec.get('year', '—')}\n\nПериоды владения:\n"
    )
    for period in rec.get("ownershipPeriods", []):
        end = period.get('to') if period.get('to') else 'н.в.'
        text += f"• {period.get('from', '—')} — {end} ({period.get('personType', '—')})\n"
    return text

def format_pledge(data):
    found = data.get("found", 0)
    if not found: return "🔒 <b>Залоги ФНП</b>\nЗалогов не найдено."
    text = f"🔒 <b>Залоги ФНП</b>\nНайдено: {found}\n\n"
    for rec in data.get("records", []):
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
        f"Марка: {var.get('brand', '—')}\nМодель: {var.get('model', '—')}\n"
        f"Года: {year_str}\nКузов: {var.get('bodyName', '—')}\n"
        f"Двигатель: {var.get('modification', '—')}\nПривод: {var.get('drive', '—')}\n"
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
            end = p.get('to') if p.get('to') else 'н.в.'
            text += f"• {p.get('from', '—')} — {end} ({p.get('personType', '—')})\n"
    return text

def format_taxi(data):
    found = data.get("found", 0)
    if not found: return "🚕 <b>Такси</b>\nВ такси не использовалось."
    text = f"🚕 <b>Такси</b>\nНайдено записей: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"📅 Период: {rec.get('dateFrom', '—')} — {rec.get('dateTo', '—')}\n"
            f"🏙 Регион: {rec.get('regionName', '—')}\n"
            f"🚘 Авто: {rec.get('carLabel', '—')} ({rec.get('year', '—')})\n"
            f"🪪 Разрешение: {rec.get('permitNumber', '—')}\n"
            f"📌 Актуально: {'Да' if rec.get('isActual') else 'Нет'}\n\n"
        )
    return text

def format_lizing(data):
    found = data.get("found", 0)
    if not found: return "💼 <b>Лизинг</b>\nВ лизинге не значится."
    text = f"💼 <b>Лизинг</b>\nНайдено записей: {found}\n\n"
    for rec in data.get("records", []):
        contract = rec.get("contract") or {}
        text += (
            f"📅 Период: {rec.get('dateStart', '—')} — {rec.get('dateEnd', '—')}\n"
            f"👤 Лизингополучатель: {rec.get('lessee', '—')}\n"
            f"📄 Договор: {contract.get('number', '—')} от {contract.get('date', '—')}\n"
            f"🚘 Предмет: {contract.get('subject', '—')}\n"
        )
        if contract.get('stopDate'):
            text += f"🛑 Окончание: {contract.get('stopDate')} ({contract.get('stopReason', '—')})\n"
        text += "\n"
    return text

def format_sharing(data):
    if not data.get("isCarsharing"):
        note = data.get("dataNote", "")
        return f"🚙 <b>Каршеринг</b>\nВ каршеринге не использовалось.\n<i>{html.escape(note)}</i>"
    company = data.get("company") or "—"
    return (
        f"🚙 <b>Каршеринг</b>\n"
        f"Использовалось в каршеринге!\n"
        f"Компания: {company}\n"
        f"<i>{html.escape(data.get('dataNote', ''))}</i>"
    )

def format_lawsuits(data):
    found = data.get("found", 0)
    if not found: return "⚖️ <b>Судебные дела</b>\nСудебных дел не найдено."
    text = f"⚖️ <b>Судебные дела</b>\nНайдено дел: {found}\n\n"
    for item in data.get("items", []):
        text += (
            f"📅 {item.get('RegistrationDate', '—')}\n"
            f"📁 Дело №{item.get('CaseNumber', '—')}\n"
            f"🏛 {item.get('InstanceLevel', '—')} ({item.get('Type', '—')})\n"
            f"📄 {item.get('FileName', '—')}\n"
        )
        if item.get('url'):
            text += f"🔗 <a href='{item.get('url')}'>Открыть дело</a>\n"
        text += "\n"
    return text

def format_autopark(data):
    found = data.get("found", 0)
    if not found: return "🔧 <b>Номер двигателя</b>\nДанные не найдены."
    text = f"🔧 <b>Номер двигателя</b>\nНайдено записей: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"🚘 {rec.get('brand', '—')} {rec.get('model', '—')} ({rec.get('year', '—')})\n"
            f"⚙️ Номер двигателя: <b>{rec.get('engineNumber', '—')}</b>\n\n"
        )
    return text

def format_customs(data):
    if not data.get("found"): return "🚢 <b>Растаможка</b>\nДанные не найдены."
    text = f"🚢 <b>Растаможка</b>\nДата запроса: {data.get('requestDate', '—')}\n\n"
    for rec in data.get("records", []):
        text += (
            f"🚘 Модель: {rec.get('model', '—')}\n"
            f"🌍 Страна: {rec.get('country', '—')}\n"
            f"📅 Дата выпуска: {rec.get('releaseDate', '—')}\n"
            f"🏢 Источник: {rec.get('source', '—')}\n\n"
        )
    return text

def format_vin2gos(data):
    found = data.get("found", 0)
    if not found: return "🔎 <b>Госномер по VIN</b>\nДанные не найдены."
    text = f"🔎 <b>Госномер по VIN</b>\nНайдено: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"🪪 Госномер: <b>{rec.get('licensePlate', '—')}</b>\n"
            f"🚘 {rec.get('brand', '—')} {rec.get('model', '—')} ({rec.get('year', '—')})\n"
            f"📅 Дата регистрации: {rec.get('date', '—')}\n"
            f"⚙️ Мощность: {rec.get('enginePower', '—')} л.с.\n\n"
        )
    return text

def format_service(data):
    found = data.get("found", 0)
    if not found: return "🛠 <b>Сервисная история</b>\nЗаписей не найдено."
    text = f"🛠 <b>Сервисная история</b>\nЗаписей: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"📅 {rec.get('date', '—')} | {rec.get('type', '—')}\n"
            f"📍 {rec.get('city', '—')}\n"
            f"📝 {rec.get('description', '—')}\n"
            f"🛣 Пробег: {rec.get('mileage', '—')} км\n\n"
        )
    return text

def format_default(title, data):
    if data.get("success") == 1:
        raw = json.dumps(data, ensure_ascii=False, indent=2)[:1000]
        return f"✅ <b>{title}</b>\n<i>(Данные получены, но парсер в разработке):</i>\n<pre>{html.escape(raw)}</pre>"
    return f"❌ <b>{title}</b>\nОшибка: {data.get('error', '—')}"

FORMATTERS = {
    "brief": format_brief,
    "accidents": format_accidents,
    "accidents_rt": format_accidents,
    "hidden": format_hidden,
    "europrotocol": format_europrotocol,
    "elpts": format_elpts,
    "osago": format_osago,
    "osago_history": format_osago_history,
    "nomerogram": format_nomerogram,
    "fines": format_fines,
    "gibdd_archive": format_gibdd_archive,
    "probeg": format_probeg,
    "offers": format_offers,
    "owners": format_owners,
    "pledge": format_pledge,
    "decode": format_decode,
    "score": format_score,
    "taxi": format_taxi,
    "lizing": format_lizing,
    "sharing": format_sharing,
    "lawsuits": format_lawsuits,
    "autopark": format_autopark,
    "customs": format_customs,
    "vin2gos": format_vin2gos,
    "service": format_service,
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

    await message.answer(
        f"Авто: <b>{html.escape(user_input)}</b>\n\nВыберите нужные блоки (можно несколько):",
        reply_markup=cart_menu_kb([]), parse_mode="HTML"
    )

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
        "Отправь новый VIN (17 символов) или госномер:\n\n<blockquote>Пример: X7TEST00000000001</blockquote>",
        parse_mode="HTML"
    )

# ---------- ОПЛАТА И ГЕНЕРАЦИЯ ----------
@router.callback_query(F.data == "generate_report")
async def generate_report(call: CallbackQuery, state: FSMContext, bot: Bot):
    await call.answer()
    data = await state.get_data()
    vin = data.get("vin")
    selected = data.get("selected", [])

    if not selected:
        await call.answer("Выберите хотя бы один блок!", show_alert=True)
        return

    if call.from_user.id in ADMIN_IDS:
        await call.message.edit_text("👑 Доступ администратора. Формирую отчёт бесплатно...")
        await proceed_report(call.message, vin, selected)
        await state.set_state(UserStates.choosing_blocks)
        await call.message.answer(
            "Отчёт готов! Чтобы проверить другой автомобиль, нажми кнопку ниже:",
            reply_markup=after_report_kb()
        )
        return

    total_price = sum(SERVICES[item][1] for item in selected)
    total_stars = sum(SERVICES[item][2] for item in selected)

    await state.update_data(pending_vin=vin, pending_selected=selected)
    await state.set_state(UserStates.waiting_for_payment)

    await call.message.edit_text(
        f"💳 <b>К оплате:</b>\n"
        f"Сумма: {total_price:.2f} ₽\n"
        f"Или: {total_stars} ⭐\n\n"
        f"Выберите удобный способ оплаты:",
        reply_markup=payment_methods_kb(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "pay_sbp")
async def pay_sbp(call: CallbackQuery):
    await call.answer("Оплата СБП находится в разработке. Пожалуйста, используйте звёзды.", show_alert=True)

@router.callback_query(F.data == "cancel_payment")
async def cancel_payment(call: CallbackQuery, state: FSMContext):
    await state.set_state(UserStates.choosing_blocks)
    await call.message.edit_text("Оплата отменена. Вы можете изменить выбор:", reply_markup=cart_menu_kb([]))

@router.callback_query(F.data == "pay_stars")
async def pay_stars(call: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    selected = data.get("pending_selected", [])
    total_stars = sum(SERVICES[item][2] for item in selected)

    prices = [LabeledPrice(label="Проверка авто", amount=total_stars)]

    await bot.send_invoice(
        chat_id=call.message.chat.id,
        title="Проверка истории автомобиля",
        description=f"Доступ к выбранным блокам проверки ({len(selected)} шт.)",
        payload="check_payment",
        provider_token="",
        currency="XTR",
        prices=prices,
        start_parameter="check",
    )
    await call.answer()

@router.pre_checkout_query()
async def pre_checkout(pre_checkout_q: PreCheckoutQuery):
    await pre_checkout_q.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment(message: Message, state: FSMContext):
    data = await state.get_data()
    vin = data.get("pending_vin")
    selected = data.get("pending_selected", [])

    await message.answer("✅ Оплата получена! Формирую отчёт...")
    await proceed_report(message, vin, selected)
    await state.set_state(UserStates.choosing_blocks)
    await message.answer(
        "Отчёт готов! Чтобы проверить другой автомобиль, нажми кнопку ниже:",
        reply_markup=after_report_kb()
    )

async def proceed_report(message: Message, vin: str, selected: list):
    total_price = sum(SERVICES[item][1] for item in selected)
    report_text = f"📄 <b>ОТЧЁТ ПО АВТО: {html.escape(vin)}</b>\nУслуг: {len(selected)} | Стоимость: {total_price:.2f} ₽\n────────────────────\n\n"

    for item in selected:
        name, price, stars, method_name = SERVICES[item]
        func = getattr(api, method_name)
        try:
            res = await func(vin)
            block_text = FORMATTERS[item](res) if item in FORMATTERS else format_default(name, res)
            report_text += block_text + "\n────────────────────\n\n"
        except Exception as e:
            report_text += f"❌ <b>{name}</b>\nОшибка: {str(e)}\n\n────────────────────\n\n"

    if len(report_text) <= 4000:
        await message.answer(report_text, parse_mode="HTML", disable_web_page_preview=True)
    else:
        chunks = report_text.split("────────────────────\n\n")
        current_msg = ""
        for chunk in chunks:
            if len(current_msg) + len(chunk) < 3500:
                current_msg += chunk + "────────────────────\n\n"
            else:
                await message.answer(current_msg, parse_mode="HTML", disable_web_page_preview=True)
                current_msg = chunk + "────────────────────\n\n"
        if current_msg:
            await message.answer(current_msg, parse_mode="HTML", disable_web_page_preview=True)
