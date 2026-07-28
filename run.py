import asyncio
import logging

from app.bot import bot, dp
from app.utils.logger import setup_logging

setup_logging()
    
logger = logging.getLogger(__name__)
    

async def main() -> None:
    logger.info("Запуск Telegram-бота...")
    
    await dp.start_polling(bot)
    

if __name__ == "__main__":
    asyncio.run(main())
    
