from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.utils.config import get_settings
from app.handlers.start import router as start_router
from app.handlers.audio import router as audio_router
from app.handlers.voice import router as voice_router
from app.middlewares.database import DatabaseMiddleware


settings = get_settings()


bot = Bot(
    token=settings.bot_token.get_secret_value(),
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML,
    ),
)

dp = Dispatcher()

dp.update.middleware(DatabaseMiddleware())

dp.include_router(start_router)
dp.include_router(voice_router)
dp.include_router(audio_router)

