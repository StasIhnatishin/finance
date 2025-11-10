import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import *
from models.db import init_db

async def main():
    bot = Bot(token=BOT_TOKEN)
    
    # Добавляем хранилище для FSM
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Регистрируем роутеры
    dp.include_router(balance.router)
    dp.include_router(addSource.router)
    dp.include_router(start.router)
    dp.include_router(deleteIncome.router) 
    dp.include_router(addCategories.router)
    dp.include_router(deleteCatigories.router)
    dp.include_router(addExpense.router)
    dp.include_router(addIncome.router)
    dp.include_router(report.router)
    dp.include_router(limit.router)
    dp.include_router(menu.router)
     
    await init_db()
    print("Bot is working...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
