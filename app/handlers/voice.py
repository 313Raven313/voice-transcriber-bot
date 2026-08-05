from aiogram import Router, F, Bot
from aiogram.types import Message

from app.services.file_service import download_file

router = Router()


@router.message(F.voice)
async def voice_handler(
    message: Message,
    bot: Bot,
):
    path = await download_file(
        bot=bot,
        file_id=message.voice.file_id,
        extension="ogg",
    )
    
    await message.answer(
    "🎤 Голосовое сообщение получено.\n"
    "Начинаю распознавание..."
    )