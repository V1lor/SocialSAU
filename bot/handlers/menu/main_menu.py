"""
Модуль для обработки главного меню приложения.
"""
from aiogram import Router, types, Bot, F
from aiogram.fsm.context import FSMContext

from bot.keyboards.inline import get_main_menu_keyboard

router = Router()

async def send_main_menu(bot: Bot, chat_id: int, state: FSMContext, text: str = "Добро пожаловать в главное меню!"):
    """
    Просто отправляет сообщение с главным меню и сохраняет его ID.
    """
    keyboard = get_main_menu_keyboard()
    menu_message = await bot.send_message(chat_id, text, reply_markup=keyboard, parse_mode="HTML")
    # Сохраняем ID, чтобы /start мог его удалить в следующий раз
    await state.update_data(main_menu_id=menu_message.message_id)

@router.callback_query(F.data.in_({"view_profiles", "filters_interests"}))
async def callback_stub(callback: types.CallbackQuery):
    """Обработчик-заглушка для нереализованных кнопок."""
    await callback.answer("Этот раздел находится в разработке.", show_alert=True)