import asyncio
import logging
from pathlib import Path
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from app.services.file_service import download_file, delete_file, MAX_BYTES
from app.services.speech.speech_service import ALLOWED
from app.services.results import send_text, keyboard
from app.services.ai import AIProcessMode
from app.services.ai.ai_service import AIError

router = Router()
logger = logging.getLogger(__name__)

@router.message(F.voice | F.audio | F.document)
async def voice_handler(message: Message, bot: Bot, runtime):
    if message.chat.type != 'private' or not message.from_user:
        await message.answer("Отправьте аудио в личный чат с ботом.")
        return
    owner = message.from_user.id
    if runtime.settings.allowed_ids and owner not in runtime.settings.allowed_ids:
        await message.answer("Доступ ограничен владельцем бота.")
        return
    media = message.voice or message.audio or message.document
    ext = 'ogg' if message.voice else Path(media.file_name or '').suffix.lower().lstrip('.')
    if not ext and message.audio:
        ext = 'mp3'
    if '.' + ext not in ALLOWED:
        await message.answer("Пришлите голосовое или аудио: OGG, MP3, WAV, FLAC, M4A, AAC, OPUS, MP4.")
        return
    if (media.file_size or 0) > MAX_BYTES or getattr(media, 'duration', 0) > runtime.settings.max_audio_seconds:
        await message.answer(f"Лимит: {runtime.settings.max_audio_seconds // 60} мин. и 20 МБ.")
        return
    if not runtime.admit(owner):
        await message.answer("Предыдущий запрос ещё выполняется или очередь заполнена. Попробуйте позже.")
        return
    path = None
    try:
        await message.answer("Принято. Распознаю; при нагрузке потребуется подождать.")
        path = await download_file(bot, media.file_id, ext)
        text = await runtime.speech.transcribe(path)
        if not text:
            await message.answer("Речь не обнаружена. Попробуйте запись без тишины и сильного шума.")
            return
        key = runtime.results.add(owner, message.chat.id, text)
        await send_text(message, text, keyboard(key))
    except ValueError:
        await message.answer("Не удалось прочитать аудио: проверьте формат, размер и длительность.")
    except Exception as exc:
        logger.exception("Audio processing failed")
        await message.answer("Не удалось обработать запись. Попробуйте ещё раз позже.")
    finally:
        if path is not None:
            delete_file(path)
        runtime.release(owner)

@router.callback_query(F.data.startswith('text:'))
async def process_text(callback: CallbackQuery, runtime):
    if not isinstance(callback.message, Message):
        await callback.answer("Сообщение недоступно")
        return
    try:
        _, key, value = callback.data.split(':')
        mode = AIProcessMode(value)
    except (ValueError, AttributeError):
        await callback.answer("Неизвестная кнопка")
        return
    owner = callback.from_user.id
    if runtime.settings.allowed_ids and owner not in runtime.settings.allowed_ids:
        await callback.answer("Доступ ограничен")
        return
    item = runtime.results.get(key, owner, callback.message.chat.id)
    if not item:
        await callback.answer("Текст устарел. Отправьте запись заново.", show_alert=True)
        return
    if owner in runtime.ai_busy or len(runtime.ai_busy) >= 3:
        await callback.answer("Обработка уже идёт или сервис занят")
        return
    await callback.answer()
    runtime.ai_busy.add(owner)
    try:
        await callback.message.answer("Обрабатываю текст…")
        try:
            text = await runtime.ai.process(item.text, mode)
        except AIError as exc:
            await callback.message.answer(str(exc) + " Исходная транскрипция остаётся доступна.")
            return
        except Exception as exc:
            logger.warning("AI processing failed: %s", type(exc).__name__)
            await callback.message.answer("AI сейчас недоступен. Исходная транскрипция сохранена; можно повторить позже.")
            return
        await send_text(callback.message, text, keyboard(key))
    finally:
        runtime.ai_busy.discard(owner)
