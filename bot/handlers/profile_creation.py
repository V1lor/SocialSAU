"""
Модуль, отвечающий за FSM-сценарий пошагового создания анкеты.
Этот модуль следует "классическому" подходу: сообщения не удаляются,
а остаются в истории чата, обеспечивая надежность и простоту отладки.
"""
from aiogram import Router, types, Bot, F
from aiogram.filters import StateFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import InputMediaPhoto, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove

from bot.db.requests import (
    check_user_profile_exists, get_all_faculties, get_majors_by_faculty,
    get_major_by_id, create_full_profile, update_full_profile
)
from bot.handlers.menu.main_menu import send_main_menu
from bot.keyboards.inline import (
    get_gender_keyboard, get_photo_keyboard, get_confirmation_keyboard
)
from bot.states.profile_states import ProfileCreationStates
from bot.handlers.menu.profile import show_profile

router = Router()

async def start_profile_creation(message: types.Message, state: FSMContext, is_editing: bool = False):
    """
    Начинает процесс создания или перезаполнения анкеты.
    Вызывается из других хендлеров.
    """
    if not is_editing and await check_user_profile_exists(message.from_user.id):
        await message.answer("У вас уже есть анкета!")
        await send_main_menu(message.bot, message.chat.id, state)
        return

    if is_editing:
        await state.update_data(is_editing=True)

    await state.set_state(ProfileCreationStates.GET_NAME)
    await message.answer("Давайте создадим вашу анкету. Как вас зовут?\n\n/cancel - для отмены")

# --- Шаги FSM ---

@router.message(ProfileCreationStates.GET_NAME, F.text)
async def get_name(message: types.Message, state: FSMContext):
    """Шаг 1: Получение и валидация имени."""
    if not (2 <= len(message.text) <= 50 and any(char.isalpha() for char in message.text)):
        await message.reply("Имя должно быть от 2 до 50 символов и содержать буквы. Попробуйте снова.")
        return

    await state.update_data(name=message.text)
    await state.set_state(ProfileCreationStates.GET_AGE)
    await message.answer("Отлично! Теперь введите ваш возраст.")

@router.message(ProfileCreationStates.GET_AGE, F.text)
async def get_age(message: types.Message, state: FSMContext):
    """Шаг 2: Получение и валидация возраста."""
    try:
        age = int(message.text)
        if not (16 <= age <= 60): raise ValueError

        await state.update_data(age=age)
        await state.set_state(ProfileCreationStates.GET_GENDER)
        await message.answer("Укажите ваш пол:", reply_markup=get_gender_keyboard())
    except ValueError:
        await message.reply("Пожалуйста, введите возраст цифрами (от 16 до 60). Попробуйте снова.")

@router.callback_query(ProfileCreationStates.GET_GENDER, F.data.startswith("gender_"))
async def get_gender(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 3: Получение пола."""
    gender = "Мужской" if callback.data == "gender_male" else "Женский"
    await state.update_data(gender=gender)
    await state.set_state(ProfileCreationStates.GET_PHOTOS)
    await callback.message.edit_text(f"Выбран пол: {gender}")
    await callback.message.answer("Теперь отправьте ваше главное фото.")
    await callback.answer()

@router.message(ProfileCreationStates.GET_PHOTOS, F.photo)
async def get_photos(message: types.Message, state: FSMContext):
    """Шаг 4: Получение фотографий (от 1 до 3)."""
    data = await state.get_data()
    photos = data.get("photos", [])

    if len(photos) >= 3:
        await message.reply("Вы уже загрузили максимальное количество фото (3). Нажмите 'Продолжить'.")
        return

    photos.append(message.photo[-1].file_id)
    await state.update_data(photos=photos)

    if len(photos) < 3:
        await message.answer(
            f"Фото добавлено! ({len(photos)}/3). Можете отправить еще или нажать 'Продолжить'.",
            reply_markup=get_photo_keyboard()
        )
    else:
        await state.set_state(ProfileCreationStates.GET_DESCRIPTION)
        await message.answer(
            f"Фото добавлено! ({len(photos)}/3). Лимит достигнут.\n\n"
            "Отлично! Теперь расскажите немного о себе."
        )

@router.callback_query(ProfileCreationStates.GET_PHOTOS, F.data == "photos_done")
async def photos_done(callback: types.CallbackQuery, state: FSMContext):
    """Обрабатывает нажатие 'Продолжить' при загрузке фото."""
    if not (await state.get_data()).get("photos"):
        await callback.answer("Пожалуйста, загрузите хотя бы одно фото.", show_alert=True)
        return
    await callback.message.edit_text("Загрузка фото завершена.")
    await state.set_state(ProfileCreationStates.GET_DESCRIPTION)
    await callback.message.answer("Отлично! Теперь расскажите немного о себе.")
    await callback.answer()

@router.message(ProfileCreationStates.GET_DESCRIPTION, F.text)
async def get_description(message: types.Message, state: FSMContext):
    """Шаг 5: Получение описания."""
    await state.update_data(description=message.text)
    await state.set_state(ProfileCreationStates.GET_FACULTY)
    faculties = await get_all_faculties()
    buttons = [[InlineKeyboardButton(text=f.name, callback_data=f"faculty_{f.id}")] for f in faculties]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("Выберите ваш факультет:", reply_markup=keyboard)

@router.callback_query(ProfileCreationStates.GET_FACULTY, F.data.startswith("faculty_"))
async def get_faculty(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 6: Получение факультета."""
    faculty_id = int(callback.data.split("_")[1])
    # Можно сохранить, если нужно для аналитики, но для анкеты не обязательно
    # await state.update_data(faculty_id=faculty_id)
    await state.set_state(ProfileCreationStates.GET_MAJOR)
    majors = await get_majors_by_faculty(faculty_id)
    buttons = [[InlineKeyboardButton(text=m.name, callback_data=f"major_{m.id}")] for m in majors]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text("Теперь выберите ваше направление:", reply_markup=keyboard)
    await callback.answer()

@router.callback_query(ProfileCreationStates.GET_MAJOR, F.data.startswith("major_"))
async def get_major(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 7: Получение направления."""
    major_id = int(callback.data.split("_")[1])
    major = await get_major_by_id(major_id)
    await state.update_data(major_id=major_id, major_name=major.name, faculty_name=major.faculty.name)
    await state.set_state(ProfileCreationStates.GET_COURSE)
    buttons = [[InlineKeyboardButton(text=str(i), callback_data=f"course_{i}")] for i in range(1, major.max_courses + 1)]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text("Укажите ваш курс:", reply_markup=keyboard)
    await callback.answer()

@router.callback_query(ProfileCreationStates.GET_COURSE, F.data.startswith("course_"))
async def get_course(callback: types.CallbackQuery, state: FSMContext):
    """Шаг 8: Получение курса и показ анкеты для подтверждения."""
    course_year = int(callback.data.split("_")[1])
    await state.update_data(course_year=course_year)
    await state.set_state(ProfileCreationStates.CONFIRMATION)

    data = await state.get_data()
    text = (
        f"<b>Ваша анкета:</b>\n\n"
        f"<b>Имя:</b> {data['name']}\n"
        f"<b>Возраст:</b> {data['age']}\n"
        f"<b>Пол:</b> {data['gender']}\n"
        f"<b>О себе:</b> {data['description']}\n\n"
        f"<b>Факультет:</b> {data['faculty_name']}\n"
        f"<b>Направление:</b> {data['major_name']}\n"
        f"<b>Курс:</b> {data['course_year']}\n\n"
        "Всё верно?"
    )

    media_group = [InputMediaPhoto(media=photo_id, caption=text if i == 0 else None, parse_mode="HTML")
                   for i, photo_id in enumerate(data['photos'])]

    await callback.message.answer_media_group(media=media_group)
    await callback.message.answer("Подтверждаете анкету?", reply_markup=get_confirmation_keyboard())
    await callback.answer()

@router.callback_query(ProfileCreationStates.CONFIRMATION, F.data == "confirm_profile")
async def confirm_profile(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    """Финальный шаг. Сохраняет анкету (создает новую или обновляет существующую)."""
    data = await state.get_data()
    user = callback.from_user
    if data.get("is_editing"):
        await update_full_profile(user.id, data)
        await state.clear()
        await callback.answer("✅ Анкета успешно обновлена!", show_alert=True)
        await show_profile(callback.message.chat.id, user.id, state, bot)
    else:
        await create_full_profile(user_id=user.id, username=user.username, data=data)
        await state.clear()
        await send_main_menu(bot, callback.message.chat.id, state, text="🎉 <b>Поздравляю!</b> Ваша анкета успешно создана!")
    # Убираем кнопки "Подтвердить/Начать заново"
    await callback.message.edit_reply_markup()
    await callback.answer()

@router.callback_query(ProfileCreationStates.CONFIRMATION, F.data == "restart_profile")
async def restart_profile_creation(callback: types.CallbackQuery, state: FSMContext):
    """Перезапуск создания анкеты."""
    await state.clear()
    # Убираем кнопки "Подтвердить/Начать заново"
    await callback.message.edit_reply_markup()
    await start_profile_creation(callback.message, state)
    await callback.answer()

# --- Универсальная отмена и "сборщик мусора" ---

@router.message(StateFilter(ProfileCreationStates), Command("cancel"))
async def cancel_creation_handler(message: types.Message, state: FSMContext, bot: Bot):
    """Обработчик для отмены процесса создания анкеты."""
    await state.clear()
    await message.answer("Создание анкеты отменено.", reply_markup=ReplyKeyboardRemove())
    await send_main_menu(bot, message.chat.id, state)

@router.message(StateFilter(ProfileCreationStates))
async def incorrect_input_handler(message: types.Message):
    """
    "Сборщик мусора". Ловит любой некорректный ввод во время создания анкеты.
    """
    await message.reply("Пожалуйста, следуйте инструкциям или отмените действие командой /cancel.")