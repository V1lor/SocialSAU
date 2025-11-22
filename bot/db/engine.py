"""
Модуль для настройки подключения к базе данных PostgreSQL.

Этот модуль отвечает за:
- Формирование URL для подключения к БД из переменных окружения.
- Создание асинхронного "движка" (engine) SQLAlchemy.
- Создание фабрики асинхронных сессий (sessionmaker).
- Функцию для инициализации таблиц в базе данных.
"""
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from bot.config import DB_HOST, DB_NAME, DB_PASS, DB_PORT, DB_USER
from bot.db.models import Base

# Создаем URL для подключения к БД.
# Использование URL.create более безопасно, т.к. оно автоматически
# экранирует спецсимволы в имени пользователя и пароле.
db_url = URL.create(
    drivername="postgresql+asyncpg",
    username=DB_USER,
    password=DB_PASS,
    host=DB_HOST,
    port=int(DB_PORT) if DB_PORT else 5432,
    database=DB_NAME
)

# Создаем асинхронный движок SQLAlchemy.
# echo=True полезен для отладки, т.к. выводит все SQL-запросы в консоль.
# Для "боевого" режима его лучше установить в False.
engine = create_async_engine(db_url, echo=False)

# Создаем фабрику сессий, через которую мы будем взаимодействовать с БД.
# expire_on_commit=False необходимо для асинхронного кода, чтобы
# объекты, полученные из БД, были доступны и после закрытия сессии.
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


async def create_db_and_tables():
    """
    Инициализирует подключение к БД и создает все таблицы.

    Эта функция должна быть вызвана один раз при старте приложения.
    Она использует metadata из базового класса моделей для создания таблиц.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)