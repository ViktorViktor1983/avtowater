from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚗 ДТП", callback_data="cat_accidents")],
        [InlineKeyboardButton(text="🔒 Ограничения и залоги", callback_data="cat_restrictions")],
        [InlineKeyboardButton(text="📊 Пробег и ТО", callback_data="cat_mileage")],
        [InlineKeyboardButton(text="👤 Владельцы и история", callback_data="cat_owners")],
        [InlineKeyboardButton(text="🚕 Такси / Каршеринг / Лизинг", callback_data="cat_commercial")],
        [InlineKeyboardButton(text="🛠 Доп. проверки", callback_data="cat_extra")],
        [InlineKeyboardButton(text="🔄 Ввести другой VIN", callback_data="reset_vin")],
    ])

def accidents_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Архив ДТП (0.8 ₽)", callback_data="run_accidents")],
        [InlineKeyboardButton(text="ДТП по базе ГИБДД (19 ₽)", callback_data="run_accidents_rt")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")],
    ])

def restrictions_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Ограничения и розыск (20 ₽)", callback_data="run_score")],
        [InlineKeyboardButton(text="Залоги ФНП (2.4 ₽)", callback_data="run_pledge")],
        [InlineKeyboardButton(text="Судебные дела", callback_data="run_lawsuits")],
        [InlineKeyboardButton(text="Исполнительные производства", callback_data="run_enforcement")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")],
    ])

def mileage_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Пробег / техосмотр ЕАИСТО", callback_data="run_probeg")],
        [InlineKeyboardButton(text="Сервисная история", callback_data="run_service")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")],
    ])

def owners_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="История регистрации (владельцы)", callback_data="run_vin")],
        [InlineKeyboardButton(text="История объявлений (цены/пробеги)", callback_data="run_offers")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")],
    ])

def commercial_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Работа в такси", callback_data="run_taxi")],
        [InlineKeyboardButton(text="Каршеринг", callback_data="run_sharing")],
        [InlineKeyboardButton(text="Лизинг", callback_data="run_lizing")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")],
    ])

def extra_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Краткие данные (1 ₽)", callback_data="run_brief")],
        [InlineKeyboardButton(text="Расшифровка VIN", callback_data="run_decode")],
        [InlineKeyboardButton(text="Госномер по VIN", callback_data="run_vin2gos")],
        [InlineKeyboardButton(text="VIN по госномеру", callback_data="run_gos2vin")],
        [InlineKeyboardButton(text="Номер двигателя", callback_data="run_autopark")],
        [InlineKeyboardButton(text="Растаможка", callback_data="run_customs")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back_to_main")],
    ])
