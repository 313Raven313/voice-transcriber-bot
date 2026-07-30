from aiogram import Router, F
from aiogram.types import Message

router = Router()


@router.message(F.voice)
async def voice_handler(message: Message):
    await message.answer("🎤 Получил голосовое сообщение")
    

@router.message(F.audio)
async def audio_handler(message: Message):
    await message.answer("🎵 Получил аудиофайл")


@router.message(F.document)
async def document_handler(message: Message):
    await message.answer("📄 Получил документ.")