"""
Модуль с обработчиками "общих" команд.
- /start: Универсальная точка входа и сброса.
- "Сборщик мусора" для текста вне FSM-состояний.
"""
from aiogram import Router, types, Bot, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext

from bot.db.requests import check_user_profile_exists
from bot.keyboards.inline import get_start_new_user_keyboard
from bot.handlers.menu.main_menu import send_main_menu

router = Router()


async def clear_all_bot_messages(chat_id: int, state: FSMContext, bot: Bot):
    """Находит ВСЕ ID сообщений, сохраненные в FSM, и удаляет их."""
    data = await state.get_data()
    keys_to_check = [
        "profile_messages", "question_message_id", "edit_menu_message_id",
        "main_menu_id", "messages_to_delete", "last_error_id",
        "confirm_delete_message_id"
    ]

    all_message_ids = []
    for key in keys_to_check:
        value = data.get(key)
        if isinstance(value, list):
            all_message_ids.extend(value)
        elif isinstance(value, int):
            all_message_ids.append(value)

    for msg_id in set(all_message_ids):
        if msg_id:
            try:
                await bot.delete_message(chat_id, msg_id)
            except TelegramBadRequest:
                pass


@router.message(CommandStart(), StateFilter("*"))
async def cmd_start_universal(message: types.Message, state: FSMContext, bot: Bot):
    """
    Универсальный обработчик /start для любой ситуации.

    Полностью чистит чат от сообщений бота, сбрасывает состояние
    и показывает либо приветствие, либо главное меню.
    """
    # 1. Сначала чистим чат, пока state еще не сброшен
    await clear_all_bot_messages(message.chat.id, state, bot)
    # 2. Теперь сбрасываем состояние
    await state.clear()
    # 3. Удаляем саму команду /start
    await message.delete()

    # 4. Выполняем стандартную логику
    if await check_user_profile_exists(message.from_user.id):
        await send_main_menu(bot, message.chat.id, state)
    else:
        user_url = f"tg://user?id={message.from_user.id}"
        user_name = message.from_user.full_name
        keyboard = get_start_new_user_keyboard()
        await message.answer(
            f"Привет, <a href='{user_url}'>{user_name}</a>!\n\n"
            "Я бот для знакомств студентов твоего университета.\n"
            "Чтобы начать, пожалуйста, создай свою анкету с помощью кнопки ниже.",
            parse_mode="HTML",
            reply_markup=keyboard
        )

@router.callback_query(F.data == "start_create_profile")
async def callback_start_create_profile(callback: types.CallbackQuery, state: FSMContext):
    """Обрабатывает нажатие кнопки 'Создать анкету'."""
    # Используем локальный импорт, чтобы избежать циклических зависимостей
    from bot.handlers.profile_creation import start_profile_creation

    await callback.message.delete()
    await start_profile_creation(callback.message, state)
    await callback.answer()

@router.message(StateFilter(None), F.text)
async def catch_all_text(message: types.Message):
    """"Сборщик мусора" для текста вне состояний."""
    await message.delete()