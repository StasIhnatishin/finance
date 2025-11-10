from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from keyboards.categories import get_categories_keyboard
from keyboards.incomeSource import get_income_sources_keyboard 
from keyboards.limitDayOrMonth import dayOrMonth_menu_kb
from keyboards.main import main_menu_kb 
from aiogram.fsm.context import FSMContext



router = Router()

user_last_msg = {}

RESERVATION = ["📊 Баланс", "➕ Додати витрату", "📑 Звіти", "⚙️ Налаштування", "➕ Додати джерело", "❌ Видалити джерело", "🔙 Назад", "➕ Додати категорію", "❌ Видалити категорію"]

async def send_or_update_menu(message: Message, kb):
    if message.from_user.id in user_last_msg:
        try:
            await message.bot.edit_message_reply_markup(
                chat_id=message.chat.id,
                message_id=user_last_msg[message.from_user.id],
                reply_markup=kb
            )
            return
        except:
            pass  

    sent_msg = await message.answer(
        text="Оберіть дію:",
        reply_markup=kb
    )
    user_last_msg[message.from_user.id] = sent_msg.message_id


@router.message(F.text == "➕ Додати витрату")
async def add_expense(message: Message, state: FSMContext):
    from .expense.addExpense import ExpenseStates 
    kb = await get_categories_keyboard(tg_id=message.from_user.id)
    await state.set_state(ExpenseStates.waiting_for_category)
    await send_or_update_menu(message, kb)


@router.message(F.text == "📑 Категорії")
async def show_categories_menu(message: Message):
    kb = await get_categories_keyboard(tg_id=message.from_user.id)
    await send_or_update_menu(message, kb)

@router.message(F.text == "💰 Додати дохід")
async def add_income(message: Message, state: FSMContext):
    from .income.addIncome import IncomeStates
    tg_id = message.from_user.id
    kb = await get_income_sources_keyboard(tg_id)
    await state.set_state(IncomeStates.waiting_for_source)
    await message.answer(
        "📂 Оберіть джерело доходу:",
        reply_markup=kb
    )


@router.message(F.text == "📑 Звіти")
async def start_report(message: Message, state: FSMContext):
    from .report.report import ReportStates
    await state.set_state(ReportStates.waiting_for_start_date)
    await message.answer("Введіть дату з якої ви хочете отримати звіт (формат день.місяць.рік, наприклад 01.09.2025):")

@router.message(F.text == "🛑 Ліміти")
async def choose_limit_period(message: Message, state: FSMContext):
    from .limit.limit import LimitStates
    await state.set_state(LimitStates.waiting_for_period)
    await message.answer("Виберіть період лиміту:", reply_markup=dayOrMonth_menu_kb)


@router.message(F.text == "🔙 Назад")
async def back_to_main_menu(message: Message):
    await message.answer(
        text="🔙 Повернення в головне меню",
        reply_markup=main_menu_kb
    )
