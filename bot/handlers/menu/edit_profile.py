"""
Модуль, отвечающий за логику редактирования анкеты.
"""
from aiogram import Router, types, Bot, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import StateFilter

from bot.states.profile_states import ProfileEditingStates
from bot.keyboards.inline import get_edit_profile_keyboard
from bot.db.requests import (
    update_profile_field, get_all_faculties, get_majors_by_faculty,
    get_major_by_id, update_profile_education
)
from .profile import show_profile, clear_profile_messages
from ..profile_creation import start_profile_creation

router = Router()


# --- Вход в меню редактирования ---

@router.callback_query(F.data == "edit_profile")
async def callback_edit_profile(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    """Вход в меню редактирования."""
    await clear_profile_messages(callback.message.chat.id, state, bot)
    await state.set_state(ProfileEditingStates.CHOOSING_FIELD)
    keyboard = get_edit_profile_keyboard()
    menu_msg = await callback.message.answer("Выберите, что хотите изменить", reply_markup=keyboard)
    await state.update_data(edit_menu_message_id=menu_msg.message_id)
    await callback.answer()


@router.callback_query(F.data == "edit_age")
async def callback_edit_age(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(ProfileEditingStates.EDIT_AGE)
    await callback.message.edit_text("Введите ваш новый возраст")
    await callback.answer()


@router.message(ProfileEditingStates.EDIT_AGE, F.text)
async def process_edit_age(message: types.Message, state: FSMContext, bot: Bot):
    await message.delete()
    data = await state.get_data()
    menu_message_id = data.get("edit_menu_message_id")

    try:
        age = int(message.text)
        if not (16 <= age <= 60): raise ValueError

        # Если все хорошо, обновляем и выходим
        await update_profile_field(message.from_user.id, "age", age)
        await bot.delete_message(message.chat.id, menu_message_id)
        await state.clear()

        await show_profile(message.chat.id, message.from_user.id, state, bot)

    except ValueError:
        # Если введено не число или не тот диапазон
        try:
            await bot.edit_message_text(
                "Пожалуйста, введите возраст цифрами (от 16 до 60).",
                chat_id=message.chat.id,
                message_id=menu_message_id
            )
        except TelegramBadRequest as e:
            # Ловим ошибку "сообщение не изменилось" и просто игнорируем ее.
            # Любую другую ошибку мы бы хотели видеть, поэтому проверяем текст.
            if "message is not modified" in str(e):
                pass
            else:
                # Если ошибка другая - выводим в консоль
                print(f"Непредвиденная ошибка при редактировании сообщения: {e}")


# --- Редактирование описания ---

@router.callback_query(F.data == "edit_description")
async def callback_edit_description(callback: types.CallbackQuery, state: FSMContext):
    """Начинает процесс редактирования описания."""
    await state.set_state(ProfileEditingStates.EDIT_DESCRIPTION)
    await callback.message.edit_text("Введите новое описание вашего профиля.")
    await callback.answer()


@router.message(ProfileEditingStates.EDIT_DESCRIPTION, F.text)
async def process_edit_description(message: types.Message, state: FSMContext, bot: Bot):
    await message.delete()
    data = await state.get_data()
    menu_message_id = data.get("edit_menu_message_id")

    if not (10 <= len(message.text) <= 500):
        try:
            await bot.edit_message_text(
                "Описание должно быть от 10 до 500 символов.",
                chat_id=message.chat.id,
                message_id=menu_message_id
            )
        except TelegramBadRequest as e:
            if "message is not modified" in str(e):
                pass
            else:
                print(f"Непредвиденная ошибка: {e}")
        return

    await update_profile_field(message.from_user.id, "description", message.text)
    await bot.delete_message(message.chat.id, menu_message_id)
    await state.clear()

    await show_profile(message.chat.id, message.from_user.id, state, bot)


# --- Изменение направления/курса ---

@router.callback_query(F.data == "edit_major")
async def callback_edit_major_start(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 1: Начинаем процесс смены направления, запрашиваем факультет."""
    await state.set_state(ProfileEditingStates.EDIT_FACULTY)

    faculties = await get_all_faculties()
    buttons = [[InlineKeyboardButton(text=f.name, callback_data=f"editfaculty_{f.id}")] for f in faculties]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await callback.message.edit_text("Выберите ваш новый факультет", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(ProfileEditingStates.EDIT_FACULTY, F.data.startswith("editfaculty_"))
async def process_edit_faculty(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 2: Получаем факультет, запрашиваем направление."""
    faculty_id = int(callback.data.split("_")[1])
    await state.set_state(ProfileEditingStates.EDIT_MAJOR)

    majors = await get_majors_by_faculty(faculty_id)
    buttons = [[InlineKeyboardButton(text=m.name, callback_data=f"editmajor_{m.id}")] for m in majors]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await callback.message.edit_text("Теперь выберите новое направление", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(ProfileEditingStates.EDIT_MAJOR, F.data.startswith("editmajor_"))
async def process_edit_major(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 3: Получаем направление, запрашиваем курс."""
    major_id = int(callback.data.split("_")[1])
    major = await get_major_by_id(major_id)
    await state.update_data(edit_major_id=major_id)

    await state.set_state(ProfileEditingStates.EDIT_COURSE)
    buttons = [[InlineKeyboardButton(text=str(i), callback_data=f"editcourse_{i}")] for i in
               range(1, major.max_courses + 1)]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await callback.message.edit_text("Укажите ваш новый курс", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(ProfileEditingStates.EDIT_COURSE, F.data.startswith("editcourse_"))
async def process_edit_course(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    course_year = int(callback.data.split("_")[1])
    data = await state.get_data()
    major_id = data['edit_major_id']

    await update_profile_education(callback.from_user.id, major_id, course_year)
    await state.clear()

    await callback.message.delete()
    await show_profile(callback.message.chat.id, callback.from_user.id, state, bot)
    await callback.answer()


@router.callback_query(F.data == "fill_again")
async def callback_fill_again(callback: types.CallbackQuery):
    """Запрашивает подтверждение на перезаполнение анкеты."""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚠️ Да, я уверен", callback_data="confirm_fill_again")],
        [InlineKeyboardButton(text="⬅️ Нет, отмена", callback_data="back_to_edit_menu")]
    ])
    await callback.message.edit_text(
        "Вы уверены, что хотите заполнить анкету заново?",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data == "confirm_fill_again")
async def process_confirm_fill_again(callback: types.CallbackQuery, state: FSMContext):
    """Запускает процесс создания анкеты, установив флаг редактирования."""
    await callback.message.delete()
    # Устанавливаем флаг в FSM, чтобы финальный хендлер знал, что делать
    await state.update_data(is_editing=True)
    await start_profile_creation(callback.message, state, is_editing=True)
    await callback.answer()

@router.callback_query(F.data == "back_to_profile_menu")
async def callback_back_to_profile_menu(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    """Возвращает к просмотру анкеты из меню редактирования."""
    await callback.message.delete()
    await state.clear()
    await show_profile(callback.message.chat.id, callback.from_user.id, state, bot)
    await callback.answer()

# --- "Сборщик мусора" ---
@router.message(StateFilter(ProfileEditingStates))
async def catch_text_in_edit_fsm(message: types.Message):
    await message.delete()


@router.callback_query(F.data == "back_to_edit_menu")
async def callback_back_to_edit_menu(callback: types.CallbackQuery, state: FSMContext):
    """Возвращает в меню выбора поля для редактирования из подтверждения."""
    await state.set_state(ProfileEditingStates.CHOOSING_FIELD)
    keyboard = get_edit_profile_keyboard()
    await callback.message.edit_text("Выберите, что хотите изменить", reply_markup=keyboard)
    await callback.answer()