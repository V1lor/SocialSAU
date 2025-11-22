"""
Модуль, описывающий структуру базы данных с использованием SQLAlchemy ORM.

Содержит классы-модели для всех сущностей приложения:
- Пользователи (User) и их роли (UserRole)
- Анкеты пользователей (Profile)
- Фотографии (Photo)
- Справочники факультетов (Faculty) и направлений (Major)
"""
import enum

from sqlalchemy import (
    BigInteger, String, ForeignKey, Boolean, Enum as SAEnum, SmallInteger
)
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(AsyncAttrs, DeclarativeBase):
    """Базовый декларативный класс для всех моделей."""
    pass


class UserRole(enum.Enum):
    """Перечисление для ролей пользователей."""
    USER = "user"
    ADMIN = "admin"


# --- Модели Пользователей и Анкет ---

class User(Base):
    """Модель пользователя Telegram."""
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True,
        doc="Уникальный идентификатор пользователя Telegram."
    )
    username: Mapped[str] = mapped_column(
        String(32), nullable=True,
        doc="Имя пользователя в Telegram (может отсутствовать)."
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, default=False,
        doc="Статус верификации аккаунта."
    )
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole), default=UserRole.USER, nullable=False,
        doc="Роль пользователя в системе (user или admin)."
    )

    profile: Mapped["Profile"] = relationship(
        back_populates="user", cascade="all, delete-orphan", lazy="joined",
        doc="Связь с анкетой пользователя (один-к-одному)."
    )


class Profile(Base):
    """Модель анкеты пользователя."""
    __tablename__ = 'profiles'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey('users.id'), unique=True,
        doc="Внешний ключ, связывающий анкету с пользователем Telegram."
    )
    name: Mapped[str] = mapped_column(
        String(50), doc="Имя, указанное в анкете."
    )
    age: Mapped[int] = mapped_column(doc="Возраст, указанный в анкете.")
    gender: Mapped[str] = mapped_column(
        String(10), doc="Пол пользователя (например, 'Мужской')."
    )
    description: Mapped[str] = mapped_column(
        String(500), doc="Текст 'о себе' в анкете."
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=False,
        doc="Статус активности анкеты (участвует ли в поиске)."
    )
    major_id: Mapped[int] = mapped_column(
        ForeignKey('majors.id'),
        doc="Внешний ключ на выбранное направление обучения."
    )
    course_year: Mapped[int] = mapped_column(
        SmallInteger, doc="Курс, на котором учится пользователь."
    )

    user: Mapped["User"] = relationship(
        back_populates="profile", lazy="joined",
        doc="Обратная связь с пользователем."
    )
    major: Mapped["Major"] = relationship(
        lazy="joined", doc="Связь с направлением обучения."
    )
    photos: Mapped[list["Photo"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan",
        doc="Список фотографий, привязанных к анкете."
    )


class Photo(Base):
    """Модель фотографии, привязанной к анкете."""
    __tablename__ = 'photos'

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(
        ForeignKey('profiles.id'),
        doc="Внешний ключ, связывающий фото с анкетой."
    )
    file_id: Mapped[str] = mapped_column(
        String, doc="Уникальный file_id фотографии в Telegram."
    )

    profile: Mapped["Profile"] = relationship(
        back_populates="photos", doc="Обратная связь с анкетой."
    )


# --- Справочники ---

class Faculty(Base):
    """Модель-справочник факультетов/институтов."""
    __tablename__ = 'faculties'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)

    majors: Mapped[list["Major"]] = relationship(
        back_populates="faculty",
        doc="Список направлений, относящихся к этому факультету."
    )


class Major(Base):
    """Модель-справочник направлений обучения."""
    __tablename__ = 'majors'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    max_courses: Mapped[int] = mapped_column(
        SmallInteger,
        doc="Максимальное количество курсов на данном направлении."
    )
    faculty_id: Mapped[int] = mapped_column(
        ForeignKey('faculties.id'),
        doc="Внешний ключ, связывающий направление с факультетом."
    )

    faculty: Mapped["Faculty"] = relationship(
        back_populates="majors",
        doc="Обратная связь с факультетом."
    )