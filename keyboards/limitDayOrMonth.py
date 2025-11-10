from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

dayOrMonth_menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="☀️ День")],
        [KeyboardButton(text="📅 Місяць")],
        [KeyboardButton(text="🔙 Назад")]
    ],
    resize_keyboard=True,
    one_time_keyboard=False
)