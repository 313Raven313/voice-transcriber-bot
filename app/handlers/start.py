import logging

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.requests import (
    get_or_create_user,
    update_last_activity,
)

logger = logging.getLogger(__name__)

router = Router()


@router.message(CommandStart())
async def start_handler(
    message: Message,
    session: AsyncSession,
):
    logger.info(
        "Получена команда /start от пользователя %s",
        message.from_user.id if message.from_user else "Unknown",
    )
        
    if message.from_user is None:
        return
    
    user = await get_or_create_user(
        session=session,
        telegram_user=message.from_user,
    )
    
    logger.info(
        "Пользователь %s успешно получен",
        user.telegram_id,
    )
    
    await update_last_activity(
        session=session,
        user=user,
    )
    
    logger.info(
        "Обновлена последняя активность пользователя %s",
        user.telegram_id,
    )
    
    logger.info(
        "Отправляем приветственное сообщение пользователю %s",
        user.telegram_id,
    )
    
    await message.answer(
        f"Привет, <b>{user.first_name}</b>! 👋\n\n"
        "Я бот для транскрибации аудио."
    )