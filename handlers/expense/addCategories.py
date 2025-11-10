from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from models import Category, User
from models.db import async_session
from sqlalchemy import select
from keyboards.categories import get_categories_keyboard
from .addExpense import ExpenseStates
router = Router()

class CategoryStates(StatesGroup):
    waiting_for_name = State()

@router.message(F.text == "➕ Додати категорію")
async def add_category_start(message: Message, state: FSMContext):
    await message.answer(
        "Введіть назву нової категорії:",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.set_state(CategoryStates.waiting_for_name)

@router.message(CategoryStates.waiting_for_name)
async def create_category(message: Message, state: FSMContext):
    category_name = message.text.strip()
    if not category_name:
        await message.answer("Назва категорії не може бути пустою. Спробуйте ще раз:")
        return

    tg_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        new_category = Category(user_id=user.id, name=category_name)
        session.add(new_category)
        await session.commit()
    kb = await get_categories_keyboard(tg_id=tg_id)
    await message.answer(f"Категорія '{category_name}' створена ✅", reply_markup=kb)
    await state.clear()
    await state.set_state(ExpenseStates.waiting_for_category)
