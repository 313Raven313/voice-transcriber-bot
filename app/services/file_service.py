import logging

from pathlib import Path
from uuid import uuid4
from app.core.paths import TEMP_DIR

from aiogram import Bot

TEMP_DIR = Path("storage/temp")

TEMP_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

logger = logging.getLogger(__name__)


async def download_file(
    bot: Bot,
    file_id: str,
    extension: str,
) -> Path:
    """
    Скачивает файл из Telegram во временную папку.
    Возвращает путь к сохраненному файлу.
    """

    file = await bot.get_file(file_id)

    filename = f"{uuid4()}.{extension}"

    destination = TEMP_DIR / filename

    await bot.download_file(
        file_path=file.file_path,
        destination=destination,
    )

    return destination


def delete_file(path: Path) -> None:
    try:
        path.unlink()
        logger.info("Файл %s удален", path)
    except FileNotFoundError:
        logger.warning("Файл %s не найден при удалении", path)
    
