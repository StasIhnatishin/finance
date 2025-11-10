from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy import select
from keyboards.main import main_menu_kb 
from models.db import async_session
from models import User, Category, IncomeSource

router = Router()

BASE_CATEGORIES = ["Їжа", "Транспорт", "Розваги", "Одяг", "Здоров'я", "Комунальні послуги"]
BASE_SOURCE_INCOME = ["Зарплатня", "Інше"]

async def create_user(tg_id: int):
    async with async_session() as session:
        user = User(id_telegram=tg_id, balance=0.0)
        session.add(user)
        await session.flush()

        for cat_name in BASE_CATEGORIES:
            category = Category(user_id=user.id, name=cat_name)
            session.add(category)

        for source_name in BASE_SOURCE_INCOME:
            sources = IncomeSource(user_id=user.id, name=source_name)
            session.add(sources)
        
        await session.commit()
    return user

@router.message(CommandStart())
async def cmd_start(message: Message):
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.id_telegram == message.from_user.id)
        )
        user = result.scalar_one_or_none()
        if not user:
            user = await create_user(message.from_user.id)

    await message.answer(
        "Привіт! 👋\n\nЯ твій фінансовий помічник.\nОбери дію:",
        reply_markup=main_menu_kb
    )
