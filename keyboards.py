from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

CHECKS = {
    "brief":     {"label": "Краткие данные",       "price": 1.0,  "method": "brief"},
    "accidents": {"label": "ДТП (архив)",          "price": 0.8,  "method": "accidents"},
    "offers":    {"label": "История объявлений",   "price": 1.5,  "method": "offers"},
    "pledge":    {"label": "Залоги ФНП",           "price": 2.4,  "method": "pledge"},
    "probeg":    {"label": "Пробег/техосмотр",     "price": 3.4,  "method": "probeg"},
    "vin":       {"label": "История владельцев",   "price": 12.0, "method": "vin"},
}

def selection_keyboard(selected: set) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, info in CHECKS.items():
        mark = "✅" if key in selected else "⬜"
        builder.button(text=f"{mark} {info['label']} — {info['price']} ₽", callback_data=f"toggle:{key}")
    builder.adjust(1)
    builder.row(
        InlineKeyboardButton(text="📊 Сформировать отчёт", callback_data="generate"),
        InlineKeyboardButton(text="🗑 Сбросить", callback_data="reset"),
    )
    return builder.as_markup()
