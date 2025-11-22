"""
Модуль для выполнения асинхронных запросов к базе данных.

Этот слой абстракции (Repository) отделяет бизнес-логику бота (хендлеры)
от логики взаимодействия с БД (SQLAlchemy).
"""
from typing import Sequence

from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload

from bot.db.engine import async_session_maker
from bot.db.models import User, Profile, Faculty, Major, Photo


# --- Функции для справочников (Faculties, Majors) ---

async def get_all_faculties() -> Sequence[Faculty]:
    """
    Возвращает список всех факультетов из базы данных.

    Returns:
        Последовательность объектов Faculty.
    """
    async with async_session_maker() as session:
        stmt = select(Faculty).order_by(Faculty.name)
        result = await session.execute(stmt)
        return result.scalars().all()


async def get_majors_by_faculty(faculty_id: int) -> Sequence[Major]:
    """
    Возвращает список направлений для указанного факультета.

    Args:
        faculty_id: ID факультета.

    Returns:
        Последовательность объектов Major.
    """
    async with async_session_maker() as session:
        stmt = select(Major).where(Major.faculty_id == faculty_id).order_by(Major.name)
        result = await session.execute(stmt)
        return result.scalars().all()


async def get_major_by_id(major_id: int) -> Major | None:
    """
    Возвращает информацию о направлении по его ID, включая связанный факультет.

    Args:
        major_id: ID направления.

    Returns:
        Объект Major или None, если не найден.
    """
    async with async_session_maker() as session:
        stmt = select(Major).options(selectinload(Major.faculty)).where(Major.id == major_id)
        result = await session.execute(stmt)
        return result.scalars().first()


# --- Функции для работы с анкетами (Users, Profiles) ---

async def check_user_profile_exists(user_id: int) -> bool:
    """
    Проверяет, существует ли анкета для данного Telegram user_id.

    Args:
        user_id: ID пользователя в Telegram.

    Returns:
        True, если анкета существует, иначе False.
    """
    async with async_session_maker() as session:
        # Используем select(Profile), т.к. нам нужно проверить именно наличие анкеты.
        stmt = select(Profile).where(Profile.user_id == user_id)
        result = await session.execute(stmt)
        return result.scalars().first() is not None


async def create_full_profile(user_id: int, username: str | None, data: dict):
    """
    Создает пользователя (если не существует) и его анкету в одной транзакции.

    Args:
        user_id: ID пользователя в Telegram.
        username: Имя пользователя в Telegram.
        data: Словарь с данными анкеты из FSM.
    """
    async with async_session_maker() as session:
        # Ищем пользователя или создаем нового (UPSERT-подобная логика)
        stmt = select(User).where(User.id == user_id)
        user = (await session.execute(stmt)).scalars().first()
        if not user:
            user = User(id=user_id, username=username)
            session.add(user)

        # Создаем профиль. is_active=True по умолчанию, т.к. анкета сразу активна.
        profile = Profile(
            user=user,
            name=data['name'],
            age=data['age'],
            gender=data['gender'],
            description=data['description'],
            major_id=data['major_id'],
            course_year=data['course_year'],
            is_active=True
        )
        session.add(profile)
        # flush нужен, чтобы profile получил свой id для создания фото
        await session.flush()

        # Создаем и привязываем фотографии
        photos = [Photo(profile_id=profile.id, file_id=photo_file_id) for photo_file_id in data['photos']]
        session.add_all(photos)

        await session.commit()


async def get_user_profile(user_id: int) -> Profile | None:
    """
    Возвращает анкету пользователя со всеми связанными данными.

    Args:
        user_id: ID пользователя в Telegram.

    Returns:
        Объект Profile или None, если анкета не найдена.
    """
    async with async_session_maker() as session:
        stmt = (
            select(Profile)
            .options(
                selectinload(Profile.photos),
                selectinload(Profile.major).selectinload(Major.faculty)
            )
            .where(Profile.user_id == user_id)
        )
        result = await session.execute(stmt)
        return result.scalars().first()


async def toggle_profile_status(user_id: int) -> bool | None:
    """
    Переключает статус активности анкеты (is_active).

    Находит анкету в базе данных, инвертирует ее статус is_active
    и сохраняет изменения в рамках одной транзакции.

    Args:
        user_id: ID пользователя в Telegram.

    Returns:
        Новый статус анкеты (True/False) или None, если анкета не найдена.
    """
    async with async_session_maker() as session:
        async with session.begin():
            stmt = select(Profile).where(Profile.user_id == user_id)
            result = await session.execute(stmt)
            profile = result.scalars().first()
            if profile:
                profile.is_active = not profile.is_active
                return bool(profile.is_active)
        return None


async def delete_user_profile(user_id: int) -> bool:
    """
    Полностью удаляет пользователя и всю связанную информацию (анкета, фото).

    Args:
        user_id: ID пользователя в Telegram.

    Returns:
        True в случае успеха, False если пользователь не найден.
    """
    async with async_session_maker() as session:
        stmt = select(User).where(User.id == user_id)
        user = (await session.execute(stmt)).scalars().first()

        if user:
            # SQLAlchemy автоматически удалит связанные Profile и Photo
            # благодаря cascade="all, delete-orphan" в моделях.
            await session.delete(user)
            await session.commit()
            return True
        return False


async def update_profile_field(user_id: int, field: str, value):
    """
    Обновляет указанное поле в анкете пользователя.

    Args:
        user_id: ID пользователя Telegram.
        field: Название поля для обновления (например, 'age').
        value: Новое значение для поля.
    """
    async with async_session_maker() as session:
        async with session.begin():
            stmt = select(Profile).where(Profile.user_id == user_id)
            result = await session.execute(stmt)
            profile = result.scalars().first()
            if profile:
                setattr(profile, field, value)


async def update_profile_education(user_id: int, major_id: int, course_year: int):
    """
    Обновляет информацию об учебе в анкете пользователя.

    Args:
        user_id: ID пользователя Telegram.
        major_id: ID нового направления.
        course_year: Новый курс.
    """
    await update_profile_field(user_id, "major_id", major_id)
    await update_profile_field(user_id, "course_year", course_year)


async def update_full_profile(user_id: int, data: dict):
    """
    Полностью обновляет существующую анкету пользователя новыми данными.
    """
    async with async_session_maker() as session:
        async with session.begin():
            profile = (await session.execute(
                select(Profile).where(Profile.user_id == user_id)
            )).scalars().first()

            if profile:
                profile.name = data['name']
                profile.age = data['age']
                profile.gender = data['gender']
                profile.description = data['description']
                profile.major_id = data['major_id']
                profile.course_year = data['course_year']

                # Удаляем старые фото
                await session.execute(delete(Photo).where(Photo.profile_id == profile.id))
                # Добавляем новые
                new_photos = [Photo(profile_id=profile.id, file_id=photo_id) for photo_id in data['photos']]
                session.add_all(new_photos)