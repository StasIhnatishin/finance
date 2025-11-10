from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from models import User, IncomeSource
from models.db import async_session
from sqlalchemy import select
from keyboards.incomeSource import get_income_sources_keyboard
from .addIncome import IncomeStates
router = Router()

class AddIncomeSourceStates(StatesGroup):
    waiting_for_source_name = State()
    
@router.message(AddIncomeSourceStates.waiting_for_source_name)
async def add_income_source_process(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    source_name = message.text.strip()

    if not source_name:
        await message.answer("Назва не може бути порожньою. Спробуйте ще раз:")
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        new_source = IncomeSource(user_id=user.id, name=source_name)
        session.add(new_source)
        await session.commit()

    kb = await get_income_sources_keyboard(tg_id)
    await message.answer(
        f"✅ Джерело доходу '{source_name}' додано.",
        reply_markup=kb
    )

    await state.clear()
    await state.set_state(IncomeStates.waiting_for_source)
    


@router.message(F.text == "➕ Додати джерело")
async def add_income_source_start(message: Message, state: FSMContext):
    await message.answer(
        "Введіть назву нового джерела доходу:",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.set_state(AddIncomeSourceStates.waiting_for_source_name)


