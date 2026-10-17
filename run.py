import asyncio
import logging
from app.utils.logger import setup_logging
from app.utils.config import get_settings
from app.bot import create_bot
from app.core.runtime import Runtime

async def main():
    setup_logging()
    settings = get_settings()
    _ = settings.allowed_ids  # Fail on malformed allowlist before polling.
    runtime = Runtime(settings)
    bot, dp = create_bot(settings)
    engine = None
    try:
        if settings.database_enabled:
            from app.database.session import engine
            from sqlalchemy import text
            async with engine.connect() as conn:
                await conn.execute(text('SELECT telegram_id FROM users LIMIT 1'))
        logging.info('Loading speech model; first launch may download model files')
        await runtime.speech.load()
        async def expire_results():
            while True:
                await asyncio.sleep(60)
                runtime.results.purge()
        cleanup = asyncio.create_task(expire_results())
        try:
            await dp.start_polling(bot, runtime=runtime, close_bot_session=False,
                allowed_updates=dp.resolve_used_update_types(), tasks_concurrency_limit=10)
        finally:
            cleanup.cancel()
            await asyncio.gather(cleanup, return_exceptions=True)
    finally:
        await runtime.ai.close()
        await bot.session.close()
        if engine is not None:
            await engine.dispose()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
