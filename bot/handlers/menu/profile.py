"""
Модуль для обработки меню 'Моя анкета'.
"""
from aiogram import Router, types, Bot, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import InputMediaPhoto

from bot.db.models import Profile
from bot.db.requests import get_user_profile, toggle_profile_status, delete_user_profile
from bot.keyboards.inline import (
    get_my_profile_keyboard, get_confirm_delete_keyboard,
    get_create_profile_after_delete_keyboard
)
from bot.states.profile_states import ProfileMenuStates
from .main_menu import send_main_menu

router = Router()

async def format_profile_text(profile: Profile) -> str:
    """Форматирует текст анкеты для вывода."""
    status = "Активна ✅" if profile.is_active else "Скрыта ⛔️"
    return (
        f"<b>{profile.name}, {profile.age}</b> (Статус: {status})\n\n"
        f"<b>Факультет:</b> {profile.major.faculty.name}\n"
        f"<b>Направление:</b> {profile.major.name}\n"
        f"<b>Курс:</b> {profile.course_year}\n\n"
        f"<i>{profile.description}</i>"
    )

async def show_profile(chat_id: int, user_id: int, state: FSMContext, bot: Bot):
    """Отправляет пользователю его анкету и кнопки управления."""
    profile = await get_user_profile(user_id)
    if not profile:
        await bot.send_message(chat_id, "Не удалось найти вашу анкету.")
        return

    await state.set_state(ProfileMenuStates.VIEWING_PROFILE)
    text = await format_profile_text(profile)
    keyboard = get_my_profile_keyboard(profile.is_active)

    media_group = [InputMediaPhoto(media=photo.file_id, caption=text if i == 0 else None, parse_mode="HTML")
                   for i, photo in enumerate(profile.photos)]

    sent_media = await bot.send_media_group(chat_id, media=media_group)
    keyboard_msg = await bot.send_message(chat_id, "Вы можете управлять анкетой.", reply_markup=keyboard)

    message_ids = [msg.message_id for msg in sent_media]
    message_ids.append(keyboard_msg.message_id)
    await state.update_data(profile_messages=message_ids)

async def clear_profile_messages(chat_id: int, state: FSMContext, bot: Bot):
    """Удаляет из чата сообщение с анкетой."""
    data = await state.get_data()
    for msg_id in data.get("profile_messages", []):
        try:
            await bot.delete_message(chat_id, msg_id)
        except TelegramBadRequest:
            pass
    await state.update_data(profile_messages=[])

@router.callback_query(F.data == "my_profile")
async def callback_my_profile(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    await callback.message.delete()
    await show_profile(callback.message.chat.id, callback.from_user.id, state, bot)
    await callback.answer()

@router.callback_query(ProfileMenuStates.VIEWING_PROFILE, F.data == "toggle_profile_status")
async def callback_toggle_status(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    await clear_profile_messages(callback.message.chat.id, state, bot)
    await toggle_profile_status(callback.from_user.id)
    await show_profile(callback.message.chat.id, callback.from_user.id, state, bot)
    await callback.answer()

@router.callback_query(ProfileMenuStates.VIEWING_PROFILE, F.data == "initiate_delete_profile")
async def callback_initiate_delete(callback: types.CallbackQuery, state: FSMContext):
    await clear_profile_messages(callback.message.chat.id, state, callback.message.bot)
    keyboard = get_confirm_delete_keyboard()
    confirm_message = await callback.message.answer("Вы уверены?", reply_markup=keyboard)
    await state.update_data(confirm_delete_message_id=confirm_message.message_id)
    await callback.answer()

@router.callback_query(ProfileMenuStates.VIEWING_PROFILE, F.data == "cancel_delete")
async def callback_cancel_delete(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await bot.delete_message(callback.message.chat.id, data['confirm_delete_message_id'])
    await show_profile(callback.message.chat.id, callback.from_user.id, state, bot)
    await callback.answer()

@router.callback_query(ProfileMenuStates.VIEWING_PROFILE, F.data == "confirm_delete")
async def callback_confirm_delete(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await bot.delete_message(callback.message.chat.id, data['confirm_delete_message_id'])

    await delete_user_profile(callback.from_user.id)
    await state.clear()

    keyboard = get_create_profile_after_delete_keyboard()
    await callback.message.answer("Ваша анкета удалена.", reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "create_profile_after_delete")
async def callback_create_after_delete(callback: types.CallbackQuery, state: FSMContext):
    """Обрабатывает нажатие на кнопку 'Создать анкету' после удаления."""
    from bot.handlers.profile_creation import start_profile_creation

    await callback.message.delete()
    await start_profile_creation(callback.message, state)
    await callback.answer()

@router.callback_query(ProfileMenuStates.VIEWING_PROFILE, F.data == "back_to_main_menu")
async def callback_back_to_menu(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    await clear_profile_messages(callback.message.chat.id, state, bot)
    await state.clear()
    await send_main_menu(bot, callback.message.chat.id, state)
    await callback.answer()

@router.message(ProfileMenuStates.VIEWING_PROFILE)
async def catch_text_in_profile_menu(message: types.Message):
    await message.delete()