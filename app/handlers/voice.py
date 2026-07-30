from aiogram import Router
from aiogram.types import Message

router = Router()


@router.message()
async def voice_handler(message: Message):
    pass