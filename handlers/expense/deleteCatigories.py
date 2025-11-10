from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from models import Category, User
from models.db import async_session
from sqlalchemy import select, delete
from keyboards.categories import get_categories_keyboard
from .addExpense import ExpenseStates
router = Router()

class DeleteCategoryStates(StatesGroup):
    waiting_for_category = State()

@router.message(F.text == "❌ Видалити категорію")
async def delete_category_start(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            return

        result = await session.execute(select(Category).where(Category.user_id == user.id))
        categories = result.scalars().all()

    keyboard_buttons = []
    for i in range(0, len(categories), 2):
        row = [KeyboardButton(text=categories[i].name)]
        if i + 1 < len(categories):
            row.append(KeyboardButton(text=categories[i + 1].name))
        keyboard_buttons.append(row)
    keyboard_buttons.append([KeyboardButton(text="🔙 Назад")])

    kb = ReplyKeyboardMarkup(
        keyboard=keyboard_buttons,
        resize_keyboard=True
    )

    await message.answer("Оберіть категорію для видалення:", reply_markup=kb)
    await state.set_state(DeleteCategoryStates.waiting_for_category)

@router.message(DeleteCategoryStates.waiting_for_category)
async def delete_category_confirm(message: Message, state: FSMContext):
    category_name = message.text.strip()
    tg_id = message.from_user.id

    if category_name == "🔙 Назад":
        kb = await get_categories_keyboard(tg_id)
        await message.answer("📂 Ваші категорії:", reply_markup=kb)
        await state.clear()
        await state.set_state(ExpenseStates.waiting_for_category)
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            await state.set_state(ExpenseStates.waiting_for_category)
            return

        result = await session.execute(
            select(Category).where(Category.user_id == user.id, Category.name == category_name)
        )
        category = result.scalar_one_or_none()
        if not category:
            await message.answer(f"Категорія '{category_name}' не знайдена. Спробуйте ще раз:")
            return

        await session.delete(category)
        await session.commit()

    await message.answer(f"Категорія '{category_name}' видалена ✅", reply_markup=ReplyKeyboardRemove())

    kb = await get_categories_keyboard(tg_id)
    await message.answer("📂 Ваші категорії:", reply_markup=kb)
    await state.clear()
    await state.set_state(ExpenseStates.waiting_for_category)
