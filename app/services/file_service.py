import logging

from pathlib import Path
from uuid import uuid4

from app.core.paths import TEMP_DIR

from aiogram import Bot

logger = logging.getLogger(__name__)


def generate_filename(extension: str) -> str:
    
    return f"{uuid4()}.{extension}"


async def download_file(
    bot: Bot,
    file_id: str,
    extension: str,
) -> Path:
    """
    Скачивает файл из Telegram.
    Возвращает путь к сохраненному файлу.
    """

    telegram_file = await bot.get_file(file_id)

    filename = generate_filename(extension)

    destination = TEMP_DIR / filename

    await bot.download_file(
        file_path=telegram_file.file_path,
        destination=destination,
    )

    logger.info("Файл сохранен: %s", destination)

    return destination


def delete_file(path: Path) -> None:
    try:
        path.unlink()
        logger.info("Файл удален: %s", path)
    except FileNotFoundError:
        logger.warning("Файл не найден при удалении: %s", path)