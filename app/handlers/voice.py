from aiogram import Router, F, Bot
from aiogram.types import Message

from app.services.file_service import download_file, delete_file
from app.services.speech.speech_service import SpeechService


router = Router()

speech = SpeechService()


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
    
    try:
        text = await speech.transcribe(path)
        
        await message.answer(text)
    finally:
        delete_file(path)
    
    