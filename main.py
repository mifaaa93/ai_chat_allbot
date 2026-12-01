"""Telegram AI chat bot."""

from __future__ import annotations

import asyncio
import logging
import sys

import telebot
from telebot import asyncio_helper
from telebot.async_telebot import AsyncTeleBot

from bot.handlers_chat import register as register_chat
from bot.handlers_settings import register as register_settings
from config import (
    BOT_API_FILE_URL, BOT_API_URL, TELEGRAM_BOT_TOKEN, USE_LOCAL_API,
    configure_logging, require_secrets,
)
from db import init_db
from models_catalog import refresh_catalog

log = logging.getLogger("allbot")

COMMANDS = [
    telebot.types.BotCommand("start", "Начать чат"),
    telebot.types.BotCommand("help", "Что умеет бот"),
    telebot.types.BotCommand("settings", "Модель и настройки"),
    telebot.types.BotCommand("new", "Новый диалог"),
]


class _HandlerErrors(telebot.ExceptionHandler):
    def handle(self, exception) -> bool:
        log.exception("telegram handler crashed", exc_info=exception)
        return True


def apply_bot_api() -> None:
    if BOT_API_URL:
        asyncio_helper.API_URL = BOT_API_URL
        asyncio_helper.REQUEST_TIMEOUT = 600
        log.info("Using local Bot API: %s", BOT_API_URL)
    if BOT_API_FILE_URL:
        asyncio_helper.FILE_URL = BOT_API_FILE_URL


def create_bot() -> AsyncTeleBot:
    tg = AsyncTeleBot(
        TELEGRAM_BOT_TOKEN,
        parse_mode=None,
        disable_web_page_preview=True,
        exception_handler=_HandlerErrors(),
    )
    register_settings(tg)
    register_chat(tg)
    return tg


async def set_commands(tg: AsyncTeleBot) -> None:
    await tg.set_my_commands(COMMANDS)
    log.info("Bot commands registered: %s", ", ".join(item.command for item in COMMANDS))


async def cloud_log_out() -> None:
    asyncio_helper.API_URL = "https://api.telegram.org/bot{0}/{1}"
    asyncio_helper.FILE_URL = "https://api.telegram.org/file/bot{0}/{1}"
    temp = AsyncTeleBot(TELEGRAM_BOT_TOKEN)
    result = await temp.log_out()
    log.info("cloud logOut: %s", result)
    await temp.close_session()


async def main() -> None:
    configure_logging()
    require_secrets()
    apply_bot_api()
    init_db()
    refresh_catalog()
    tg = create_bot()
    me = await tg.get_me()
    await set_commands(tg)
    log.info("Bot @%s started local_api=%s", me.username, USE_LOCAL_API)
    await tg.infinity_polling(skip_pending=True, timeout=60, request_timeout=90)


if __name__ == "__main__":
    if "--log-out" in sys.argv:
        configure_logging()
        require_secrets()
        asyncio.run(cloud_log_out())
    else:
        asyncio.run(main())
