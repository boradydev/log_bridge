import logging

from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.utils.backoff import BackoffConfig
from aiogram_i18n import I18nMiddleware
from aiogram_i18n.cores import FluentRuntimeCore

from src.core.paths import PROJECT_DIR
from src.presentation.telegram.dispatcher import (
    tg_dispatcher,
)
from src.presentation.telegram.settings import TelegramSettings
from src.settings import AppSettings


async def telegram_app(app_settings: AppSettings) -> None:
    logger = logging.getLogger(__name__)
    i18n_core = FluentRuntimeCore(
        path=PROJECT_DIR / "src/core/locales/source/{locale}",
    )
    await i18n_core.startup()

    i18n_middleware = I18nMiddleware(core=i18n_core)
    telegram_settings = TelegramSettings()

    session = AiohttpSession(proxy=telegram_settings.HTTP_PROXY)
    bot = Bot(token=telegram_settings.BOT_TOKEN, session=session)

    logger.info("Bot started and background tasks launched")

    try:
        await tg_dispatcher.start_polling(
            bot,
            app_settings=app_settings,
            telegram_settings=telegram_settings,
            i18n_middleware=i18n_middleware,
            handle_signals=True,
            backoff_config=BackoffConfig(
                min_delay=1.0,
                max_delay=60.0,
                factor=1.5,
                jitter=0.1,
            ),
        )

    except Exception as exc:
        logger.error(f"Critical error: {exc}. Crashing for systemd restart.")
        raise
    finally:
        logger.info("Shutting down and cleaning up tasks...")
        await bot.session.close()
        await i18n_core.shutdown()
