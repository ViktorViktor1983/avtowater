from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Словарь всех услуг: id: (Название для кнопки, Цена, Метод API)
SERVICES = {
    "brief": ("Краткие данные", 1.0, "get_brief"),
    "accidents": ("ДТП (архив)", 0.8, "get_accidents"),
    "probeg": ("Пробег/ТО", 3.4, "get_probeg"),
    "owners": ("Владельцы", 12.0, "get_vin"),
    "offers": ("Объявления", 1.5, "get_offers"),
    "pledge": ("Залоги ФНП", 2.4, "get_pledge"),
    "score": ("Ограничения", 20.0, "get_score"),
    "taxi": ("Такси", 5.0, "get_taxi"),
    "accidents_rt": ("ДТП (ГИБДД)", 19.0, "get_accidents_rt"),
    "decode": ("Расшифровка VIN", 1.6, "get_decode"),
}

def cart_menu_kb(selected: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    total_price = 0.0
    
    # Выводим кнопки услуг
    for key, (name, price, _) in SERVICES.items():
        is_selected = key in selected
        if is_selected:
            total_price += price
            icon = "✅"
        else:
            icon = "⬜"
            
        builder.button(text=f"{icon} {name} — {price} ₽", callback_data=f"toggle_{key}")

    # Выстраиваем кнопки по 1 или 2 в ряд
    builder.adjust(1)
    
    # Добавляем кнопку формирования отчета и сброса
    if selected:
        builder.row(InlineKeyboardButton(text=f"📊 Сформировать отчёт ({total_price:.2f} ₽)", callback_data="generate_report"))
    
    builder.row(InlineKeyboardButton(text="🗑 Сбросить", callback_data="reset_cart"))
    builder.row(InlineKeyboardButton(text="🔄 Ввести другой VIN", callback_data="reset_vin"))
    
    return builder.as_markup()
