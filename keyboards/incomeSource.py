from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from models import User
from models.incomeSource import IncomeSource  # <-- импортируем класс, а не модуль
from models.db import async_session
from sqlalchemy import select

async def get_income_sources_keyboard(tg_id: int) -> ReplyKeyboardMarkup:
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.id_telegram == tg_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return ReplyKeyboardMarkup(resize_keyboard=True)

        result = await session.execute(
            select(IncomeSource).where(IncomeSource.user_id == user.id)
        )
        sources = result.scalars().all()

    source_buttons = []
    row = []
    for i, source in enumerate(sources, start=1):
        row.append(KeyboardButton(text=source.name))
        if i % 2 == 0:
            source_buttons.append(row)
            row = []
    if row:
        source_buttons.append(row)

    control_buttons = [
        [KeyboardButton(text="➕ Додати джерело")],
        [KeyboardButton(text="❌ Видалити джерело")],
        [KeyboardButton(text="🔙 Назад")]
    ]

    keyboard = ReplyKeyboardMarkup(
        keyboard=source_buttons + control_buttons,
        resize_keyboard=True
    )
    
    return keyboard
