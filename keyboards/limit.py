from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

limit_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Додати ліміт")],
        [KeyboardButton(text="❌ Прибрати ліміт")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True,
    one_time_keyboard=False
)