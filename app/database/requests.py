import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, UTC
from aiogram.types import User as TelegramUser

from app.database.models.user import User

logger = logging.getLogger(__name__)


async def get_user_by_telegram_id(
    session: AsyncSession,
    telegram_id: int,
) -> User | None:
    
    logger.info(
        "Поиск пользователя %s",
        telegram_id,
    )
    
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    
    user = result.scalar_one_or_none()

    if user is not None:
        logger.info(
            "Пользователь %s найден",
            telegram_id,
        )
    else:
        logger.info(
            "Пользователь %s не найден",
            telegram_id,
        )

    return user


async def create_user(
    session: AsyncSession,
    telegram_user: TelegramUser,
) -> User:
    logger.info(
        "Создаем пользователя %s",
        telegram_user.id,
    )
    
    user = User(
        telegram_id=telegram_user.id,
        username=telegram_user.username,
        first_name=telegram_user.first_name,
        last_name=telegram_user.last_name,
        language_code=telegram_user.language_code,
    )
    
    session.add(user)
    
    await session.commit()
    
    logger.info(
        "Пользователь %s успешно создан",
        telegram_user.id,
    )
    
    return user


async def get_or_create_user(
    session: AsyncSession,
    telegram_user: TelegramUser,
) -> User:
    user = await get_user_by_telegram_id(
        session=session,
        telegram_id=telegram_user.id,
    )
    
    if user is None:
        user = await create_user(
            session=session,
            telegram_user=telegram_user,
        )
    
    return user


async def update_last_activity(
    session: AsyncSession,
    user: User,
) -> None:
    user.last_activity_at = datetime.now(UTC)
    
    logger.info(
        "Обновляем last_activity_at пользователя %s",
        user.telegram_id,
    )
    
    await session.commit()
    
    logger.info(
        "last_activity_at пользователя %s обновлен",
        user.telegram_id,
    )
    

