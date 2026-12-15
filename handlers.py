import html
import json

from aiogram import Router, F, Bot
from aiogram.types import (
    CallbackQuery, Message, PreCheckoutQuery, LabeledPrice,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from keyboards import cart_menu_kb, payment_methods_kb, start_kb, SERVICES
import avtovincod_api as api

router = Router()

ADMIN_IDS = {6095682277, 922299707}

TEST_VIN = "X7TEST00000000001"


class UserStates(StatesGroup):
    waiting_for_vin = State()
    choosing_blocks = State()
    waiting_for_payment = State()


def after_report_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Старт — проверить другой VIN", callback_data="reset_vin")]
    ])


# ============ ПЕРЕВОД СЛОВ API ============

HIDDEN_TYPES_MAP = {
    "salvage_auction": "Аукцион битых авто (Salvage)",
    "repair_estimate": "Расчёт стоимости ремонта",
    "insurance_payment": "Страховая выплата",
    "accident": "ДТП",
    "accident_abroad": "ДТП за границей",
    "theft": "Угон",
    "total_loss": "Полная гибель",
    "flood": "Залив / утопленник",
}

STATUS_MAP = {
    "active": "Активен (действует)",
    "inactive": "Закрыт / неактивен",
    "expired": "Истёк",
    "terminated": "Расторгнут",
}


def translate_hidden_type(t: str) -> str:
    return HIDDEN_TYPES_MAP.get(t, t)


def translate_status(s: str) -> str:
    return STATUS_MAP.get(str(s).lower(), s)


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
    if not found: return "🚗 <b>ДТП (архив)</b>\nДТП не найдены."
    text = f"🚗 <b>ДТП (архив)</b>\nНайдено случаев: {found}\n\n"
    for rec in data.get("records", []):
        text += (
            f"📅 {rec.get('date', '—')} | {rec.get('type', '—')}\n"
            f"📍 {rec.get('region', '—')}\n"
            f"🚘 {rec.get('brand', '')} {rec.get('model', '')}\n"
            f"💥 {rec.get('damageState', '—')}\n\n"
        )
    return text

def format_accidents_rt(data):
    found = data.get("found", 0)
    if not found: return "🚗 <b>ДТП (база ГИБДД)</b>\nДТП не найдены."
    text = f"🚗 <b>ДТП (база ГИБДД)</b>\nНайдено случаев: {found}\n\n"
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
    events = data.get("events") or []
    if not found and not events:
        return "🛠 <b>Скрытые повреждения</b>\nСкрытых повреждений не найдено."
    text = f"🛠 <b>Скрытые повреждения</b>\nНайдено событий: {found or len(events)}\n\n"
    for ev in events:
        raw_type = ev.get("type", "—")
        t = translate_hidden_type(raw_type)
        date = ev.get("date") or ev.get("year") or "—"
        text += f"📅 {date} | <b>{html.escape(t)}</b>\n"
        if ev.get("kind"):
            text += f"   Вид: {html.escape(translate_hidden_type(ev['kind']))}\n"
        if ev.get("region"):
            text += f"   Регион: {ev['region']}\n"
        if ev.get("damage"):
            dmg = ", ".join(ev["damage"]) if isinstance(ev["damage"], list) else str(ev["damage"])
            text += f"   Повреждения: {dmg}\n"
        if ev.get("country"):
            text += f"   Страна: {ev['country']}\n"
        text += "\n"
    return text

def format_europrotocol(data):
    found = data.get("found", 0)
    items = data.get("items") or []
    if not found and not items:
        return "📄 <b>Европротокол</b>\nЗаписей не найдено."
    text = f"📄 <b>Европротокол</b>\nНайдено: {found or len(items)}\n\n"
    for it in items:
        text += (
            f"📅 {it.get('date', '—')}\n"
            f"🏢 Страховая: {it.get('insurer', '—')}\n"
            f"📄 Полис: {it.get('policy', '—')}\n"
            f"🆔 Дело: {it.get('caseId', '—')}\n\n"
        )
    return text

def format_elpts(data):
    found = data.get("found", 0)
    records = data.get("records") or []
    if not found and not records:
        return "📘 <b>Электронный ПТС</b>\nДанные не найдены."
    text = "📘 <b>Электронный ПТС</b>\n\n"
    for rec in records:
        text += (
            f"🌍 Страна: {rec.get('country', '—')}\n"
            f"🚗 Тип: {rec.get('type', '—')}\n"
            f"💰 Утильсбор: {rec.get('displosal_fee', '—')}\n"
            f"🔒 Ограничения: {rec.get('restrictions_status', '—')}\n"
            f"🛃 Таможня: {rec.get('customs_restrictions_status', '—')}\n"
            f"📅 Последнее действие: {rec.get('last_reg_action', '—')}\n"
            f"🏭 Год выпуска: {rec.get('production', '—')}\n\n"
        )
    return text

def format_osago(data):
    found = data.get("found", 0)
    policies = data.get("policies") or []
    if not found and not policies:
        return "🛡 <b>Полис ОСАГО</b>\nДействующих полисов не найдено."
    text = f"🛡 <b>Полис ОСАГО</b>\nНайдено: {found or len(policies)}\n\n"
    for pol in policies:
        text += (
            f"🏢 Страховая: {pol.get('companyName', '—')}\n"
            f"📄 Полис: {pol.get('policySerial', '')} {pol.get('policyNumber', '—')}\n"
            f"📅 Период: {pol.get('startDate', '—')} — {pol.get('endDate', '—')}\n"
            f"📌 Статус: {translate_status(pol.get('status', '—'))}\n\n"
        )
    return text

def format_osago_history(data):
    found = data.get("found", 0)
    policies = data.get("policies") or data.get("records") or []
    if not found and not policies:
        return "📚 <b>История ОСАГО</b>\nЗаписей не найдено."
    text = f"📚 <b>История ОСАГО</b>\nНайдено: {found or len(policies)}\n\n"
    for pol in policies:
        text += (
            f"🏢 {pol.get('companyName') or pol.get('insurer') or '—'}\n"
            f"📄 {pol.get('policySerial', '')} {pol.get('policyNumber') or pol.get('number') or '—'}\n"
            f"📅 {pol.get('startDate') or pol.get('dateFrom') or '—'} — {pol.get('endDate') or pol.get('dateTo') or '—'}\n\n"
        )
    return text

def format_nomerogram(data):
    photos = data.get("photos") or []
    if not photos:
        return "📸 <b>Фото авто (Номерограм)</b>\nФотографий не найдено."
    text = f"📸 <b>Фото авто (Номерограм)</b>\nНайдено: {len(photos)}\n\n"
    for url in photos:
        text += f"🔗 <a href='{url}'>Фото</a>\n"
    return text

def format_gibdd_archive(data):
    rec = data.get("record") or {}
    records = data.get("records") or []
    if not rec and not records:
        return "📜 <b>Архив ГИБДД</b>\nДанные не найдены."
    text = "📜 <b>Архив ГИБДД</b>\n"
    if rec:
        text += f"Модель: {rec.get('model', '—')}\nГод: {rec.get('year', '—')}\n"
        periods = rec.get("ownershipPeriods") or []
        if periods:
            text += "\nПериоды регистрации:\n"
            for p in periods:
                end = p.get('to') or 'н.в.'
                text += f"• {p.get('from', '—')} — {end} ({p.get('personType', '—')})\n"
    else:
        text += f"Записей: {len(records)}\n"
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
        status = translate_status(rec.get('status', '—'))
        text += (
            f"📅 {rec.get('register_date', '—')}\n"
            f"Статус: {status}\n"
            f"Залогодержатель: {pledgee_name}\n\n"
        )
    return text

def format_decode(data):
    variants = data.get("variants", [])
    if not variants: return "🔍 <b>Расшифровка VIN</b>\nДанные не найдены."
    var = variants[0]
    years = var.get('years', {})
    year_str = f"{years.get('start', '—')} - {years.get('finish', 'н.в.')}" if years.get('start') else '—'
    drive_map = {"FWD": "Передний", "RWD": "Задний", "AWD": "Полный", "4WD": "Полный"}
    drive = drive_map.get(var.get('drive'), var.get('drive', '—'))
    return (
        f"🔍 <b>Расшифровка VIN</b>\n"
        f"Марка: {var.get('brand', '—')}\nМодель: {var.get('model', '—')}\n"
        f"Года: {year_str}\nКузов: {var.get('bodyName', '—')}\n"
        f"Двигатель: {var.get('modification', '—')}\nПривод: {drive}\n"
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
    src_map = {"provider": "Провайдер"}
    for rec in data.get("records", []):
        src = src_map.get(rec.get('source'), rec.get('source', '—'))
        text += (
            f"🚘 Модель: {rec.get('model', '—')}\n"
            f"🌍 Страна: {rec.get('country', '—')}\n"
            f"📅 Дата выпуска: {rec.get('releaseDate', '—')}\n"
            f"🏢 Источник: {src}\n\n"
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
    "accidents_rt": format_accidents_rt,
    "hidden": format_hidden,
    "europrotocol": format_europrotocol,
    "elpts": format_elpts,
    "osago": format_osago,
    "osago_history": format_osago_history,
    "nomerogram": format_nomerogram,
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

@router.callback_query(F.data == "use_test_vin")
async def use_test_vin(call: CallbackQuery, state: FSMContext):
    await call.answer("Загружаю тестовый VIN…")
    await state.update_data(vin=TEST_VIN, selected=[])
    await state.set_state(UserStates.choosing_blocks)
    await call.message.edit_text(
        f"🧪 <b>Тестовый режим</b>\n"
        f"Авто: <b>{TEST_VIN}</b>\n\n"
        f"⚠️ <i>Все данные в ответах произвольные и тестовые. Проверка бесплатна.</i>\n\n"
        f"Выберите нужные блоки (можно несколько):",
        reply_markup=cart_menu_kb([], is_test=True),
        parse_mode="HTML"
    )


@router.message(UserStates.waiting_for_vin)
async def process_vin(message: Message, state: FSMContext):
    user_input = message.text.strip().upper()
    if len(user_input) < 4:
        await message.answer("Слишком короткий запрос. Введи VIN или госномер.")
        return

    await state.update_data(vin=user_input, selected=[])
    await state.set_state(UserStates.choosing_blocks)

    is_test = (user_input == TEST_VIN)
    test_note = ""
    if is_test:
        test_note = "⚠️ <i>Данные в тестовом отчёте произвольные и тестовые. Проверка бесплатна.</i>\n\n"

    await message.answer(
        f"Авто: <b>{html.escape(user_input)}</b>\n{test_note}Выберите нужные блоки (можно несколько):",
        reply_markup=cart_menu_kb([], is_test=is_test), parse_mode="HTML"
    )


@router.callback_query(UserStates.choosing_blocks, F.data.startswith("toggle_"))
async def toggle_service(call: CallbackQuery, state: FSMContext):
    service_key = call.data.replace("toggle_", "")
    data = await state.get_data()
    selected = data.get("selected", [])
    is_test = (data.get("vin") == TEST_VIN)

    if service_key in selected:
        selected.remove(service_key)
    else:
        selected.append(service_key)

    await state.update_data(selected=selected)
    await call.message.edit_reply_markup(reply_markup=cart_menu_kb(selected, is_test=is_test))
    await call.answer()


@router.callback_query(F.data == "reset_cart")
async def reset_cart(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    is_test = (data.get("vin") == TEST_VIN)
    await state.update_data(selected=[])
    await call.message.edit_reply_markup(reply_markup=cart_menu_kb([], is_test=is_test))
    await call.answer("Выбор сброшен")


@router.callback_query(F.data == "reset_vin")
async def reset_vin(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(UserStates.waiting_for_vin)
    await call.message.edit_text(
        "Отправь новый VIN (17 символов) или госномер:\n\n"
        "⚠️ <i>В тестовом режиме все данные произвольные.</i>\n\n"
        "<blockquote>Пример: X7TEST00000000001</blockquote>",
        parse_mode="HTML",
        reply_markup=start_kb()
    )


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()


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

    # Тестовый VIN — всегда бесплатно для всех
    if vin == TEST_VIN:
        await call.message.edit_text("🧪 Тестовый режим. Формирую отчёт бесплатно...")
        await proceed_report(call.message, vin, selected)
        await state.set_state(UserStates.choosing_blocks)
        await call.message.answer(
            "Отчёт готов! Чтобы проверить другой автомобиль, нажми кнопку ниже:",
            reply_markup=after_report_kb()
        )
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
    data = await state.get_data()
    is_test = (data.get("vin") == TEST_VIN)
    await state.set_state(UserStates.choosing_blocks)
    await call.message.edit_text(
        "Оплата отменена. Вы можете изменить выбор:",
        reply_markup=cart_menu_kb([], is_test=is_test)
    )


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
    is_test = (vin == TEST_VIN)

    await message.answer("✅ Оплата получена! Формирую отчёт...")
    await proceed_report(message, vin, selected)
    await state.set_state(UserStates.choosing_blocks)
    await message.answer(
        "Отчёт готов! Чтобы проверить другой автомобиль, нажми кнопку ниже:",
        reply_markup=after_report_kb()
    )


async def proceed_report(message: Message, vin: str, selected: list):
    total_price = sum(SERVICES[item][1] for item in selected)

    if vin == TEST_VIN:
        report_text = (
            f"📄 <b>ОТЧЁТ ПО АВТО: {html.escape(vin)}</b>\n"
            f"Услуг: {len(selected)} | Стоимость: <b>ТЕСТ (бесплатно)</b>\n"
            f"⚠️ <i>Данные в тестовом отчёте произвольные и тестовые.</i>\n"
            f"────────────────────\n\n"
        )
    else:
        report_text = (
            f"📄 <b>ОТЧЁТ ПО АВТО: {html.escape(vin)}</b>\n"
            f"Услуг: {len(selected)} | Стоимость: {total_price:.2f} ₽\n"
            f"────────────────────\n\n"
        )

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
