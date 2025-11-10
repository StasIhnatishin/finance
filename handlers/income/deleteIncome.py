from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from models import User, IncomeSource
from models.db import async_session
from sqlalchemy import select, delete
from keyboards.incomeSource import get_income_sources_keyboard
from .addIncome import IncomeStates
router = Router()

class DeleteIncomeSourceStates(StatesGroup):
    waiting_for_source = State()


@router.message(F.text == "❌ Видалити джерело")
async def delete_income_source_start(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            return

        result = await session.execute(select(IncomeSource).where(IncomeSource.user_id == user.id))
        sources = result.scalars().all()

    if not sources:
        await message.answer("У вас немає джерел доходу для видалення.")
        return

    keyboard_buttons = []
    for i in range(0, len(sources), 2):
        row = [KeyboardButton(text=sources[i].name)]
        if i + 1 < len(sources):
            row.append(KeyboardButton(text=sources[i + 1].name))
        keyboard_buttons.append(row)
    keyboard_buttons.append([KeyboardButton(text="🔙 Назад")])

    kb = ReplyKeyboardMarkup(
        keyboard=keyboard_buttons,
        resize_keyboard=True
    )

    await message.answer("Оберіть джерело доходу для видалення:", reply_markup=kb)
    await state.set_state(DeleteIncomeSourceStates.waiting_for_source)


@router.message(DeleteIncomeSourceStates.waiting_for_source)
async def delete_income_source_confirm(message: Message, state: FSMContext):
    source_name = message.text.strip()
    tg_id = message.from_user.id

    if source_name == "🔙 Назад":
        kb = await get_income_sources_keyboard(tg_id)
        await message.answer("💰 Ваші джерела доходу:", reply_markup=kb)
        await state.clear()
        await state.set_state(IncomeStates.waiting_for_source)
        return

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        result = await session.execute(
            select(IncomeSource).where(IncomeSource.user_id == user.id, IncomeSource.name == source_name)
        )
        source = result.scalar_one_or_none()
        if not source:
            await message.answer(f"Джерело доходу '{source_name}' не знайдено. Спробуйте ще раз:")
            return

        await session.delete(source)
        await session.commit()

    await message.answer(f"Джерело доходу '{source_name}' видалене ✅", reply_markup=ReplyKeyboardRemove())

    kb = await get_income_sources_keyboard(tg_id)
    await message.answer("💰 Ваші джерела доходу:", reply_markup=kb)
    await state.clear()
    await state.set_state(IncomeStates.waiting_for_source)
