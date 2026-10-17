from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
router = Router()

@router.message(CommandStart())
@router.message(Command('help'))
async def start_handler(message: Message, runtime):
    if runtime.settings.allowed_ids and (not message.from_user or message.from_user.id not in runtime.settings.allowed_ids):
        await message.answer("Доступ ограничен владельцем бота.")
        return
    await message.answer(
        "Пришлите голосовое сообщение или аудиофайл на русском языке.\n"
        f"Лимит: {runtime.settings.max_audio_seconds // 60} минут, 20 МБ.\n\n"
        "Сначала получите исходную транскрипцию. Затем кнопками можно исправить текст, "
        "структурировать его или сделать краткое содержание.\n"
        "Распознавание выполняется локально. При нажатии AI-кнопок текст передаётся Gemini.\n"
        "Кнопки доступны до часа (до 100 последних записей); после перезапуска нужно отправить аудио заново."
    )
    if runtime.settings.database_enabled and message.from_user:
        from app.database.session import async_session_factory
        from app.database.requests import get_or_create_user, update_last_activity
        async with async_session_factory() as session:
            user = await get_or_create_user(session, message.from_user)
            await update_last_activity(session, user)
