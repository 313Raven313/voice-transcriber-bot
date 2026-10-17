from aiogram import Bot, Dispatcher
from app.handlers.start import router as start_router
from app.handlers.voice import router as voice_router

def create_bot(settings):
    bot = Bot(token=settings.bot_token.get_secret_value())
    dp = Dispatcher()
    dp.include_router(start_router)
    dp.include_router(voice_router)
    return bot, dp
