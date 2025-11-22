"""
Модуль для загрузки и хранения конфигурационных данных приложения.

Этот модуль использует python-dotenv для чтения переменных окружения из файла .env,
что позволяет безопасно хранить чувствительные данные, такие как токены и пароли,
вне системы контроля версий.
"""
import os
from dotenv import load_dotenv
from typing import Final


load_dotenv()


BOT_TOKEN: Final[str | None] = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("Необходимо указать токен бота в файле .env (BOT_TOKEN)")


DB_HOST: Final[str | None] = os.getenv('DB_HOST')
DB_PORT: Final[str | None] = os.getenv('DB_PORT')
DB_USER: Final[str | None] = os.getenv('DB_USER')
DB_PASS: Final[str | None] = os.getenv('DB_PASS')
DB_NAME: Final[str | None] = os.getenv('DB_NAME')