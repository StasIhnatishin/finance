from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from models import Category, User
from models.db import async_session
from sqlalchemy import select

async def get_categories_keyboard(tg_id: int) -> ReplyKeyboardMarkup:
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.id_telegram == tg_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return ReplyKeyboardMarkup(resize_keyboard=True) 

        result = await session.execute(
            select(Category).where(Category.user_id == user.id)
        )
        categories = result.scalars().all()

    category_buttons = []
    row = []
    for i, cat in enumerate(categories, start=1):
        row.append(KeyboardButton(text=cat.name))
        if i % 2 == 0:
            category_buttons.append(row)
            row = []
    if row: 
        category_buttons.append(row)

    control_buttons = [
        [KeyboardButton(text="➕ Додати категорію")],
        [KeyboardButton(text="❌ Видалити категорію")],
        [KeyboardButton(text="🔙 Назад")]
    ]

    keyboard = ReplyKeyboardMarkup(
        keyboard=category_buttons + control_buttons,
        resize_keyboard=True
    )
    
    return keyboard
