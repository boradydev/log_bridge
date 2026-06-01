import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram_i18n import I18nMiddleware

from src.infrastructure.filesystem import LogFile
from src.infrastructure.telegram.notifier import TelegramNotifier
from src.presentation.log_dispatchers.auth import auth_log_launcher
from src.presentation.log_dispatchers.banned import banned_log_launcher
from src.presentation.telegram.settings import TelegramSettings
from src.settings import AppSettings


async def on_startup(
    dispatcher: Dispatcher,
    bot: Bot,
    app_settings: AppSettings,
    telegram_settings: TelegramSettings,
    i18n_middleware: I18nMiddleware,
) -> None:
    notifier = TelegramNotifier(bot=bot, chat_ids=[telegram_settings.CHAT_ID])

    coroutines = [
        banned_log_launcher(
            i18n_middleware=i18n_middleware,
            notifier=notifier,
            logfile=LogFile(app_settings.BANNED_LOG_PATH),
        ),
        auth_log_launcher(
            i18n_middleware=i18n_middleware,
            notifier=notifier,
            logfile=LogFile(app_settings.AUTH_LOG_PATH),
        ),
    ]
    dispatcher.workflow_data["tasks"] = [
        asyncio.create_task(coroutine) for coroutine in coroutines
    ]
    await notifier.send_message("Bot online")


async def on_shutdown(dispatcher: Dispatcher) -> None:
    logger = logging.getLogger(__name__)
    for task in dispatcher.workflow_data["tasks"]:
        logger.info(task.get_coro().__name__ + " is cancelled")
        task.cancel()

    await asyncio.gather(*dispatcher.workflow_data["tasks"], return_exceptions=True)


tg_dispatcher = Dispatcher()
tg_dispatcher.startup.register(on_startup)
tg_dispatcher.shutdown.register(on_shutdown)
