"""
Модуль для создания и возврата инлайн-клавиатур (кнопок под сообщениями).

Каждая функция в этом модуле отвечает за создание конкретной клавиатуры,
что позволяет переиспользовать их в разных хендлерах и сохраняет код чистым.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """
    Возвращает инлайн-клавиатуру для главного меню приложения.

    Returns:
        Объект InlineKeyboardMarkup с кнопками главного меню.
    """
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❤️ Смотреть анкеты", callback_data="view_profiles")],
            [InlineKeyboardButton(text="👤 Моя анкета", callback_data="my_profile")],
            [InlineKeyboardButton(text="🔎 Фильтры и интересы", callback_data="filters_interests")],
        ]
    )
    return keyboard


def get_my_profile_keyboard(is_active: bool) -> InlineKeyboardMarkup:
    """
    Возвращает клавиатуру для меню управления анкетой.

    Текст кнопки статуса (Активировать/Деактивировать) зависит от
    текущего статуса анкеты.

    Args:
        is_active: Текущий статус анкеты (True, если активна).

    Returns:
        Объект InlineKeyboardMarkup с кнопками управления анкетой.
    """
    status_text = "🔴 Деактивировать" if is_active else "🟢 Активировать"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Редактировать", callback_data="edit_profile")],
            [InlineKeyboardButton(text=status_text, callback_data="toggle_profile_status")],
            [InlineKeyboardButton(text="🗑️ Удалить анкету", callback_data="initiate_delete_profile")],
            [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_to_main_menu")]
        ]
    )
    return keyboard


def get_confirm_delete_keyboard() -> InlineKeyboardMarkup:
    """
    Возвращает клавиатуру для подтверждения удаления анкеты.

    Returns:
        Объект InlineKeyboardMarkup с кнопками "Да" и "Нет".
    """
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⚠️ Да, удалить", callback_data="confirm_delete")],
            [InlineKeyboardButton(text="⬅️ Нет, отмена", callback_data="cancel_delete")]
        ]
    )
    return keyboard


def get_create_profile_after_delete_keyboard() -> InlineKeyboardMarkup:
    """
    Возвращает клавиатуру с кнопкой 'Создать анкету',
    показываемую после успешного удаления старой анкеты.

    Returns:
        Объект InlineKeyboardMarkup с одной кнопкой.
    """
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Создать новую анкету", callback_data="create_profile_after_delete")]
        ]
    )
    return keyboard


def get_start_new_user_keyboard() -> InlineKeyboardMarkup:
    """
    Возвращает клавиатуру с кнопкой 'Создать анкету' для
    приветственного сообщения новому пользователю.

    Returns:
        Объект InlineKeyboardMarkup с одной кнопкой.
    """
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Создать анкету", callback_data="start_create_profile")]
        ]
    )
    return keyboard


def get_gender_keyboard() -> InlineKeyboardMarkup:
    """Возвращает клавиатуру для выбора пола."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Мужской ♂️", callback_data="gender_male")],
        [InlineKeyboardButton(text="Женский ♀️", callback_data="gender_female")],
    ])


def get_photo_keyboard() -> InlineKeyboardMarkup:
    """Возвращает клавиатуру с кнопкой 'Продолжить' для этапа загрузки фото."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Продолжить", callback_data="photos_done")]
    ])


def get_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Возвращает клавиатуру для подтверждения или перезапуска создания анкеты."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Сохранить", callback_data="confirm_profile")],
        [InlineKeyboardButton(text="❌ Начать заново", callback_data="restart_profile")]
    ])

def get_edit_profile_keyboard() -> InlineKeyboardMarkup:
    """Возвращает клавиатуру для меню редактирования анкеты."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Описание", callback_data="edit_description")],
            [InlineKeyboardButton(text="🎂 Возраст", callback_data="edit_age")],
            [InlineKeyboardButton(text="🎓 Учебное место", callback_data="edit_major")],
            # [InlineKeyboardButton(text="📸 Фотографии", callback_data="edit_photos")], # Заглушка на будущее
            [InlineKeyboardButton(text="🔄 Заполнить заново", callback_data="fill_again")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_profile_menu")]
        ]
    )
    return keyboard