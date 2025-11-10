from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

main_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📊 Баланс")],
        [KeyboardButton(text="➕ Додати витрату"), KeyboardButton(text="💰 Додати дохід")],
        [KeyboardButton(text="📑 Звіти")],
        [KeyboardButton(text="🛑 Ліміти")]
    ],
    resize_keyboard=True,
    one_time_keyboard=False
)
