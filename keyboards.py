from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Словарь всех услуг: id: (Название, Цена в рублях, Цена в звёздах, Метод API)
SERVICES = {
    "brief": ("Краткие данные", 2.0, 2, "get_brief"),
    "accidents": ("ДТП (архив)", 1.6, 2, "get_accidents"),
    "probeg": ("Пробег/ТО", 6.8, 5, "get_probeg"),
    "owners": ("Владельцы", 24.0, 16, "get_vin"),
    "offers": ("Объявления", 3.0, 2, "get_offers"),
    "pledge": ("Залоги ФНП", 4.8, 3, "get_pledge"),
    "score": ("Ограничения", 40.0, 27, "get_score"),
    "taxi": ("Такси", 10.0, 7, "get_taxi"),
    "accidents_rt": ("ДТП (ГИБДД)", 38.0, 25, "get_accidents_rt"),
    "decode": ("Расшифровка VIN", 3.2, 2, "get_decode"),
}

def cart_menu_kb(selected: list) -> InlineKeyboardMarkup:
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
        # Кнопка формирования отчета (показывает итоговую цену)
        builder.row(InlineKeyboardButton(
            text=f"📊 Сформировать отчёт ({total_price:.2f} ₽ / {total_stars} ⭐)",
            callback_data="generate_report"
        ))

    builder.row(InlineKeyboardButton(text="🗑 Сбросить", callback_data="reset_cart"))
    builder.row(InlineKeyboardButton(text="🔄 Ввести другой VIN", callback_data="reset_vin"))
    
    return builder.as_markup()


def payment_methods_kb() -> InlineKeyboardMarkup:
    """Клавиатура выбора способа оплаты (появляется после нажатия 'Сформировать отчёт')."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Оплатить звёздами", callback_data="pay_stars")],
        [InlineKeyboardButton(text="💳 Оплатить через СБП", callback_data="pay_sbp")],
        [InlineKeyboardButton(text="⬅ Отмена", callback_data="cancel_payment")],
    ])
