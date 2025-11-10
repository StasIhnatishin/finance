from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func
from models import User, Expense, Category, Income, IncomeSource
from models.db import async_session
from datetime import datetime

router = Router()

class ReportStates(StatesGroup):
    waiting_for_start_date = State()
    waiting_for_end_date = State()

# --- Шаг 2: ввод даты конца ---
@router.message(ReportStates.waiting_for_start_date)
async def enter_start_date(message: Message, state: FSMContext):
    try:
        start_date = datetime.strptime(message.text.strip(), "%d.%m.%Y").date()
        await state.update_data(start_date=start_date)
        await state.set_state(ReportStates.waiting_for_end_date)
        await message.answer("Введіть по котру дату ви хочете отримати звіт (формат день.місяць.рік, наприклад 30.09.2025):")
    except ValueError:
        await message.answer("Неправильний формат. Використовуйте день.місяць.рік (наприклад 01.09.2025):")


# --- Шаг 3: генерация отчёта ---
@router.message(ReportStates.waiting_for_end_date)
async def enter_end_date(message: Message, state: FSMContext):
    tg_id = message.from_user.id
    data = await state.get_data()
    start_date = data.get("start_date")

    try:
        end_date = datetime.strptime(message.text.strip(), "%d.%m.%Y").date()
    except ValueError:
        await message.answer("Неправильний формат. Використовуйте день.місяць.рік (наприклад 30.09.2025):")
        return

    if end_date < start_date:
        await message.answer("Дата кінця не може бути раніше дати початку.")
        return

    async with async_session() as session:
        # Получаем пользователя
        result = await session.execute(select(User).where(User.id_telegram == tg_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer("Користувач не знайдений.")
            await state.clear()
            return

        # --- Надходження ---
        result = await session.execute(
            select(Income.source_id, func.sum(Income.amount))
            .where(
                Income.user_id == user.id,
                Income.date >= start_date,
                Income.date <= end_date
            )
            .group_by(Income.source_id)
        )
        incomes = result.all()
        total_income = sum([row[1] for row in incomes])

        max_income_info = None
        if incomes:
            max_source_id, max_amount = max(incomes, key=lambda x: x[1])
            source = await session.get(IncomeSource, max_source_id)
            percent = (max_amount / total_income * 100) if total_income else 0
            max_income_info = f"{source.name}, {max_amount} грн, {percent:.1f}%"

        # --- Витрати ---
        result = await session.execute(
            select(Expense.category_id, func.sum(Expense.amount))
            .where(
                Expense.user_id == user.id,
                Expense.date >= start_date,
                Expense.date <= end_date
            )
            .group_by(Expense.category_id)
        )
        expenses = result.all()
        total_expense = sum([row[1] for row in expenses])

        max_expense_info = None
        if expenses:
            max_cat_id, max_amount = max(expenses, key=lambda x: x[1])
            category = await session.get(Category, max_cat_id)
            percent = (max_amount / total_expense * 100) if total_expense else 0
            max_expense_info = f"{category.name}, {max_amount} грн, {percent:.1f}%"

    # Формируем отчет
    report = f"📊 Звіт з {start_date.strftime('%d.%m.%Y')} по {end_date.strftime('%d.%m.%Y')}:\n\n"

    report += f"Надходження: {total_income} грн\n"
    report += f"Найбільші надходження: {max_income_info if max_income_info else 'немає'}\n\n"

    report += f"Витрати: {total_expense} грн\n"
    report += f"Найбільші витрати: {max_expense_info if max_expense_info else 'немає'}"

    await message.answer(report)
    await state.clear()
