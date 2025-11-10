from aiogram import Router, F
from aiogram.types import Message
from models import User
from models.db import async_session
from sqlalchemy import select

router = Router()

@router.message(F.text == "📊 Баланс")
async def show_balance(message: Message):
    tg_id = message.from_user.id

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()

    if not user:
        await message.answer("Користувач не знайдений.")
        return

    await message.answer(f"📊 Ваш поточний баланс: {user.balance} грн")
