from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from models import User, Category, Expense
from models.db import async_session
from sqlalchemy import select
from keyboards.categories import get_categories_keyboard
from handlers.menu import RESERVATION
from keyboards.main import main_menu_kb
from utils.checkLimit import check_limit

router = Router()

class ExpenseStates(StatesGroup):
    waiting_for_category = State()
    waiting_for_amount = State()


@router.message(ExpenseStates.waiting_for_amount)
async def enter_expense_amount(message: Message, state: FSMContext):
    tg_id = message.from_user.id

    try:
        amount = float(message.text.replace(',', '.'))
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Некоректна сума. Введіть число більше нуля:")
        return
    
    limit_msg = await check_limit(tg_id, amount)
    if limit_msg:
        await message.answer(limit_msg)

    data = await state.get_data()
    category_id = data.get("selected_category_id")
    category_name = data.get("selected_category_name")

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        result = await session.execute(
            select(Category.id).where(
                Category.user_id == user.id, Category.id == category_id
            )
        )
        if result.first() is None:
            await message.answer("Категорія не знайдена. Спробуйте ще раз.")
            await state.clear()
            return

        expense = Expense(
            user_id=user.id,
            category_id=category_id,
            amount=amount
        )
        session.add(expense)

        user.balance -= amount
        session.add(user)

        await session.commit()

        await session.refresh(expense)  
        category = await session.get(Category, category_id)

    await message.answer(
        f"✅ Витрата додана:\n"
        f"Категорія: {category.name}\n"
        f"Сума: {expense.amount} грн\n"
        f"Баланс: {user.balance} грн"
    )

    kb = await get_categories_keyboard(tg_id)
    await message.answer("📂 Ваші категорії:", reply_markup=kb)

    await state.set_state(ExpenseStates.waiting_for_category)


@router.message(ExpenseStates.waiting_for_category)
async def choose_category(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    text = message.text.strip()

    if text in RESERVATION:
        await state.clear()
        await message.answer(
            "🔙 Повернення в головне меню",
            reply_markup=main_menu_kb
        )
        return
        return
    
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        result = await session.execute(
            select(Category.id, Category.name)
            .where(Category.user_id == user.id, Category.name == text)
        )
        category_row = result.first()

        if not category_row:
            await message.answer("❌ Такої категорії немає, спробуйте ще раз.")
            return


    category_id, category_name = category_row

    await state.update_data(
        selected_category_id=category_id,
        selected_category_name=category_name
    )
    await state.set_state(ExpenseStates.waiting_for_amount)

    await message.answer(
        f"Введіть суму витрат для категорії '{category_name}':",
        reply_markup=ReplyKeyboardRemove()
    )
