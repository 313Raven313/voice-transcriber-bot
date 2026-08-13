from aiogram import Router, F, Bot
from aiogram.types import Message

from app.services.file_service import download_file, delete_file
from app.services.speech.speech_service import SpeechService
from app.core.limits import FREE_MAX_AUDIO_SECONDS


router = Router()

speech = SpeechService()


@router.message(F.voice)
async def voice_handler(
    message: Message,
    bot: Bot,
):
    if message.voice.duration > FREE_MAX_AUDIO_SECONDS:
        minutes = FREE_MAX_AUDIO_SECONDS // 60
        
        await message.answer(
            f"Голосовое сообщение слишком длинное.\n"
            f"Максимальная длительность - {minutes} мин."
        )
        return
    
    path = await download_file(
        bot=bot,
        file_id=message.voice.file_id,
        extension="ogg",
    )
    
    try:
        text = await speech.transcribe(path)
        
        await message.answer(text)
    finally:
        delete_file(path)
    
    