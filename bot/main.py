import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand  # <-- 1. Импортируем класс BotCommand

# Импортируем роутеры из пакета handlers
from bot.handlers import user_commands, profile_creation
from bot.handlers.menu import main_menu as main_menu_router
from bot.handlers.menu import edit_profile as edit_profile_router
from bot.handlers.menu import profile as profile_router
# Импортируем токен из нашего файла конфигурации
from bot.config import BOT_TOKEN
# Импортируем нашу функцию для создания таблиц в БД
from bot.db.engine import create_db_and_tables

# Включаем логирование, чтобы видеть в консоли, что происходит с ботом
logging.basicConfig(level=logging.INFO)


async def set_main_menu(bot: Bot):
    """
    Устанавливает единственную команду /start в меню бота.
    """
    main_menu_commands = [
        BotCommand(command="/start", description="🏁 Перезапуск / Главное меню")
    ]
    await bot.set_my_commands(main_menu_commands)


async def main():
    # Эта функция будет вызвана при запуске бота
    # Она создает таблицы в БД, если их еще нет
    await create_db_and_tables()

    # Создаем объекты Бота и Диспетчера
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # --- 2. ВЫЗЫВАЕМ ФУНКЦИЮ УСТАНОВКИ МЕНЮ ---
    # Это нужно сделать после создания объекта bot, но до начала поллинга
    await set_main_menu(bot)

    # 1. Сначала регистрируем роутер с "глобальными" командами (/start)
    dp.include_router(user_commands.router)

    # 2. Затем - все остальные, более специфичные роутеры
    dp.include_router(profile_creation.router)
    dp.include_router(main_menu_router.router)
    dp.include_router(profile_router.router)
    dp.include_router(edit_profile_router.router)

    # Пропускаем все старые апдейты
    await bot.delete_webhook(drop_pending_updates=True)
    # Запускаем long polling
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот был остановлен")