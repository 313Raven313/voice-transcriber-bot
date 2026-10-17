from datetime import datetime, UTC
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.database.models.user import User

async def get_or_create_user(session, telegram_user):
    await session.execute(insert(User).values(
        telegram_id=telegram_user.id, username=telegram_user.username,
        first_name=telegram_user.first_name, last_name=telegram_user.last_name,
        language_code=telegram_user.language_code,
    ).on_conflict_do_nothing(index_elements=['telegram_id']))
    await session.commit()
    return (await session.execute(select(User).where(User.telegram_id == telegram_user.id))).scalar_one()

async def update_last_activity(session, user):
    user.last_activity_at = datetime.now(UTC)
    await session.commit()
