from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from models import User, Limit
from models.db import async_session

from keyboards.limitDayOrMonth import dayOrMonth_menu_kb
from keyboards.limit import limit_menu_kb
from keyboards.main import main_menu_kb

router = Router()

class LimitStates(StatesGroup):
    waiting_for_period = State()
    waiting_for_action = State()
    waiting_for_amount = State()

# --- Шаг 1: выбор периода ---
@router.message(LimitStates.waiting_for_period)
async def period_selected(message: Message, state: FSMContext):
    text = message.text.strip()
    if text == "☀️ День":
        await state.update_data(period="daily")
    elif text == "📅 Місяць":
        await state.update_data(period="monthly")
    elif text == "🔙 Назад":
        await state.clear()
        await message.answer("🔙 Повернення в головне меню", reply_markup=main_menu_kb)
        return
    else:
        await message.answer("❌ Виберіть один із варіантів!")
        return

    await state.set_state(LimitStates.waiting_for_action)
    tg_id = message.from_user.id

    async with async_session() as session:
        # Загружаем пользователя с лимитом сразу
        result = await session.execute(
            select(User)
            .options(selectinload(User.limit))
            .where(User.id_telegram == tg_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        period = (await state.get_data())["period"]
        limit_msg = ""
        if user.limit:
            if period == "daily" and user.limit.daily_limit is not None:
                limit_msg = f"Ваш ліміт на день: {user.limit.daily_limit} грн"
            elif period == "monthly" and user.limit.monthly_limit is not None:
                limit_msg = f"Ваш ліміт на місяць: {user.limit.monthly_limit} грн"

    await message.answer(limit_msg or "Немає встановленого ліміту.", reply_markup=limit_menu_kb)

# --- Шаг 2: выбор действия ---
@router.message(LimitStates.waiting_for_action)
async def action_selected(message: Message, state: FSMContext):
    text = message.text.strip()
    tg_id = message.from_user.id
    data = await state.get_data()
    period = data.get("period")

    if text == "➕ Додати ліміт":
        await state.set_state(LimitStates.waiting_for_amount)
        await message.answer("Введіть суму ліміту (грн):", reply_markup=ReplyKeyboardRemove())
        return

    if text == "❌ Прибрати ліміт":
        async with async_session() as session:
            result = await session.execute(
                select(User)
                .options(selectinload(User.limit))
                .where(User.id_telegram == tg_id)
            )
            user = result.scalar_one_or_none()
            if not user:
                await message.answer("Користувач не знайдений.")
                await state.clear()
                return

            if not user.limit:
                await message.answer("Ліміт ще не встановлено.")
            else:
                if period == "daily":
                    user.limit.daily_limit = None
                elif period == "monthly":
                    user.limit.monthly_limit = None
                session.add(user.limit)
                await session.commit()
                await message.answer("✅ Ліміт видалено!")

        await state.set_state(LimitStates.waiting_for_action)
        await message.answer("Що бажаєте зробити далі?", reply_markup=limit_menu_kb)
        return

    if text == "🔙 Назад":
        await state.set_state(LimitStates.waiting_for_period)
        await message.answer("Виберіть період лиміту:", reply_markup=dayOrMonth_menu_kb)
        return

    await message.answer("❌ Виберіть один із варіантів!")

# --- Шаг 3: ввод суммы лимита ---
@router.message(LimitStates.waiting_for_amount)
async def set_limit_amount(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    data = await state.get_data()
    period = data.get("period")

    try:
        amount = float(message.text.replace(",", "."))
        if amount <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Введіть правильну суму більше нуля!")
        return

    async with async_session() as session:
        result = await session.execute(
            select(User)
            .options(selectinload(User.limit))
            .where(User.id_telegram == tg_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        if not user.limit:
            limit = Limit(user_id=user.id)
            session.add(limit)
            await session.flush()
            user.limit = limit

        if period == "daily":
            user.limit.daily_limit = amount
        elif period == "monthly":
            user.limit.monthly_limit = amount

        session.add(user.limit)
        await session.commit()

    await message.answer(f"✅ Ліміт встановлено: {amount} грн")
    await state.set_state(LimitStates.waiting_for_action)
    await message.answer("Що бажаєте зробити далі?", reply_markup=limit_menu_kb)
