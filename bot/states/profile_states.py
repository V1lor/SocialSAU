"""
Модуль, описывающий FSM-состояния (Finite State Machine) для разных сценариев.

Состояния используются для ведения пользователя по многошаговым процессам,
таким как создание анкеты или ее редактирование.
"""
from aiogram.fsm.state import StatesGroup, State


class ProfileCreationStates(StatesGroup):
    """Состояния для процесса пошагового создания анкеты."""

    GET_NAME = State()          # Ожидание ввода имени.
    GET_AGE = State()           # Ожидание ввода возраста.
    GET_GENDER = State()        # Ожидание выбора пола (нажатие кнопки).
    GET_PHOTOS = State()        # Ожидание отправки фотографий.
    GET_DESCRIPTION = State()   # Ожидание ввода текста "о себе".
    GET_FACULTY = State()       # Ожидание выбора факультета.
    GET_MAJOR = State()         # Ожидание выбора направления.
    GET_COURSE = State()        # Ожидание выбора курса.
    CONFIRMATION = State()      # Ожидание подтверждения анкеты.


class ProfileMenuStates(StatesGroup):
    """Состояния для навигации по меню управления анкетой."""

    VIEWING_PROFILE = State()   # Пользователь находится в меню просмотра своей анкеты.


class ProfileEditingStates(StatesGroup):
    """Состояния для процесса редактирования отдельных полей анкеты."""
    CHOOSING_FIELD = State() # Ожидание выбора поля для редактирования
    EDIT_AGE = State()
    EDIT_DESCRIPTION = State()
    EDIT_FACULTY = State()
    EDIT_MAJOR = State()
    EDIT_COURSE = State()