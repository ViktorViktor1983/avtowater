from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

# id: (Название, Цена ₽ (x2), Цена ⭐, Метод API)
SERVICES = {
    "brief": ("Краткие данные", 2.0, 2, "get_brief"),
    "accidents": ("ДТП (архив)", 1.6, 2, "get_accidents"),
    "hidden": ("Скрытые повреждения", 16.0, 10, "get_hidden"),
    "europrotocol": ("Европротокол", 11.0, 7, "get_europrotocol"),
    "probeg": ("Пробег/ТО", 6.8, 5, "get_probeg"),
    "owners": ("История владельцев", 24.0, 16, "get_vin"),
    "offers": ("История объявлений", 3.0, 2, "get_offers"),
    "pledge": ("Залоги ФНП", 4.8, 3, "get_pledge"),
    "score": ("Ограничения/Розыск", 40.0, 27, "get_score"),
    "taxi": ("Работа в такси", 10.0, 7, "get_taxi"),
    "accidents_rt": ("ДТП (база ГИБДД)", 38.0, 25, "get_accidents_rt"),
    "decode": ("Расшифровка VIN", 3.2, 2, "get_decode"),
    "elpts": ("Электронный ПТС", 2.0, 2, "get_elpts"),
    "osago": ("Полис ОСАГО", 3.0, 2, "get_osago"),
    "osago_history": ("История ОСАГО", 6.0, 4, "get_osago_history"),
    "nomerogram": ("Фото авто (Номерограм)", 3.4, 2, "get_nomerogram"),
    "gibdd_archive": ("Архив ГИБДД", 6.0, 4, "get_gibdd_archive"),
    "sharing": ("Каршеринг", 8.0, 5, "get_sharing"),
    "lizing": ("Лизинг", 8.0, 5, "get_lizing"),
    "lawsuits": ("Судебные дела", 12.0, 8, "get_lawsuits"),
    "service": ("Сервисная история", 14.0, 10, "get_service"),
    "autopark": ("Номер двигателя", 1.6, 2, "get_autopark"),
    "customs": ("Растаможка", 10.0, 7, "get_customs"),
    "vin2gos": ("Госномер по VIN", 12.0, 8, "get_vin2gos"),
}


def start_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🧪 Тест (бесплатно) — X7TEST00000000001",
            callback_data="use_test_vin"
        )]
    ])


def cart_menu_kb(selected: list, is_test: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    total_price = 0.0
    total_stars = 0

    for key, (name, price, stars, _) in SERVICES.items():
        is_selected = key in selected
        if is_selected:
            total_price += price
            total_stars += stars
            icon = "✅"
        else:
            icon = "⬜"

        builder.button(
            text=f"{icon} {name} — {price} ₽ ({stars} ⭐)",
            callback_data=f"toggle_{key}"
        )

    builder.adjust(1)

    if selected:
        if is_test:
            btn_text = "🧪 СФОРМИРОВАТЬ ОТЧЁТ • ТЕСТ (БЕСПЛАТНО)"
        else:
            btn_text = f"🔷 СФОРМИРОВАТЬ ОТЧЁТ • {total_price:.2f} ₽ ({total_stars} ⭐) 🔷"

        builder.row(InlineKeyboardButton(text=btn_text, callback_data="generate_report"))

    builder.row(InlineKeyboardButton(text="🗑 Сбросить выбор", callback_data="reset_cart"))
    builder.row(InlineKeyboardButton(text="🔄 Ввести другой VIN", callback_data="reset_vin"))

    return builder.as_markup()


def payment_methods_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Оплатить звёздами", callback_data="pay_stars")],
        [InlineKeyboardButton(text="💳 Оплатить через СБП", callback_data="pay_sbp")],
        [InlineKeyboardButton(text="⬅ Отмена", callback_data="cancel_payment")],
    ])
