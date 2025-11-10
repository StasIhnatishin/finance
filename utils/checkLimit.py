from datetime import datetime
from sqlalchemy import select, func, extract
from sqlalchemy.orm import selectinload
from models import User, Expense
from models.db import async_session

async def check_limit(tg_id: int, amount: float):
    """
    Проверяет лимит пользователя перед добавлением новой траты.
    Возвращает сообщение о превышении лимита или None.
    """
    now = datetime.now()
    today = now.date()
    this_month = today.month
    this_year = today.year

    async with async_session() as session:
        # Получаем пользователя вместе с лимитом
        result = await session.execute(
            select(User)
            .options(selectinload(User.limit))
            .where(User.id_telegram == tg_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return "Користувач не знайдений."

        limit = user.limit
        if not limit:
            return None  # лимитов нет

        # --- Считаем потраченные суммы ---
        # День
        result = await session.execute(
            select(func.sum(Expense.amount))
            .where(
                Expense.user_id == user.id,
                Expense.date == today
            )
        )
        spent_today = result.scalar() or 0

        # Месяц
        result = await session.execute(
            select(func.sum(Expense.amount))
            .where(
                Expense.user_id == user.id,
                extract('month', Expense.date) == this_month,
                extract('year', Expense.date) == this_year
            )
        )
        spent_month = result.scalar() or 0

        messages = []

        # Проверка дневного лимита
        if limit.daily_limit is not None:
            total_today = spent_today + amount
            if total_today > limit.daily_limit:
                messages.append(f"❌ Ви перевищили денний ліміт ({total_today}/{limit.daily_limit} грн)!")
            elif total_today > 0.9 * limit.daily_limit:
                messages.append(f"⚠️ Денний ліміт майже вичерпано ({total_today}/{limit.daily_limit} грн)")

        # Проверка месячного лимита
        if limit.monthly_limit is not None:
            total_month = spent_month + amount
            if total_month > limit.monthly_limit:
                messages.append(f"❌ Ви перевищили місячний ліміт ({total_month}/{limit.monthly_limit} грн)!")
            elif total_month > 0.9 * limit.monthly_limit:
                messages.append(f"⚠️ Місячний ліміт майже вичерпано ({total_month}/{limit.monthly_limit} грн)")

        if messages:
            return "\n".join(messages)

    return None
