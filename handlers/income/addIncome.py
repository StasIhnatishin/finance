from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from models import User, IncomeSource, Income 
from models.db import async_session
from sqlalchemy import select
from keyboards.incomeSource import get_income_sources_keyboard
from handlers.menu import RESERVATION
from keyboards.main import main_menu_kb

router = Router()

class IncomeStates(StatesGroup):
    waiting_for_source = State()
    waiting_for_amount = State()

@router.message(IncomeStates.waiting_for_source)
async def choose_income_source(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    source_name = message.text.strip()

    if source_name in RESERVATION:
        await state.clear()
        await message.answer(
            "🔙 Повернення в головне меню",
            reply_markup=main_menu_kb
        )
        return
    
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            return

        result = await session.execute(
            select(IncomeSource.id, IncomeSource.name)
            .where(IncomeSource.user_id == user.id, IncomeSource.name == source_name)
        )
        source_row = result.first()
        if not source_row:
            return

        source_id, source_name = source_row

    await state.update_data(selected_source_id=source_id, selected_source_name=source_name)
    await state.set_state(IncomeStates.waiting_for_amount)

    await message.answer(
        f"Введіть суму доходу для джерела '{source_name}':",
        reply_markup=ReplyKeyboardRemove()
    )


@router.message(IncomeStates.waiting_for_amount)
async def enter_income_amount(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    data = await state.get_data()
    source_id = data.get("selected_source_id")
    source_name = data.get("selected_source_name")

    try:
        amount = float(message.text.replace(',', '.'))
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Некоректна сума. Введіть число більше нуля:")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        income = Income(user_id=user.id, source_id=source_id, amount=amount)
        session.add(income)

        user.balance += amount
        session.add(user)

        await session.commit()

        await session.refresh(income)
        source = await session.get(IncomeSource, source_id)

    await message.answer(
        f"✅ Дохід додано:\n"
        f"Джерело: {source.name}\n"
        f"Сума: {income.amount} грн\n"
        f"Баланс: {user.balance} грн"
    )

    kb = await get_income_sources_keyboard(tg_id)
    await message.answer("📂 Ваші джерела доходів:", reply_markup=kb)

    await state.set_state(IncomeStates.waiting_for_source)
