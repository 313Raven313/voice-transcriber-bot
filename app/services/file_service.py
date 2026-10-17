import logging
from pathlib import Path
from uuid import uuid4
from app.core.paths import TEMP_DIR

MAX_BYTES = 20_000_000

def delete_file(path):
    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        logging.getLogger(__name__).warning("Не удалось удалить временный файл")

async def download_file(bot, file_id, extension):
    info = await bot.get_file(file_id)
    if not info.file_path or (info.file_size or 0) > MAX_BYTES:
        raise ValueError("Файл недоступен или превышает 20 МБ")
    destination = TEMP_DIR / f"{uuid4().hex}.{extension}"
    try:
        await bot.download_file(info.file_path, destination=destination, timeout=120)
        if not 0 < destination.stat().st_size <= MAX_BYTES:
            raise ValueError("Пустой или слишком большой файл")
        return destination
    except BaseException:
        delete_file(destination)
        raise
