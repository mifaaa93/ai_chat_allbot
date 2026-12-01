"""Load settings from the ignored .env file."""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()


def _normalize_bot_api_url(url: str | None, kind: str) -> str | None:
    if not url:
        return None
    if "{0}" in url and "{1}" in url:
        return url
    url = url.rstrip("/")
    if kind == "api":
        if url.endswith("/bot"):
            return url + "{0}/{1}"
        return url + "/bot{0}/{1}"
    if url.endswith("/file/bot"):
        return url + "{0}/{1}"
    return url + "/file/bot{0}/{1}"


BOT_API_URL = _normalize_bot_api_url(os.getenv("BOT_API_URL", "").strip() or None, "api")
BOT_API_FILE_URL = _normalize_bot_api_url(os.getenv("BOT_API_FILE_URL", "").strip() or None, "file")
_api_data = os.getenv("BOT_API_DATA_DIR", "").strip()
BOT_API_DATA_DIR = Path(_api_data).expanduser().resolve() if _api_data else None
CONTAINER_API_DIR = Path("/var/lib/telegram-bot-api")
USE_LOCAL_API = bool(BOT_API_URL)
CVC_API_KEY = os.getenv("CVC_API_KEY", "").strip()
CVC_BASE_URL = os.getenv("CVC_BASE_URL", "https://ru.cheapvibecode.ru/v1").strip().rstrip("/")
CVC_MODEL = os.getenv("CVC_MODEL", "gpt-6-luna").strip()
CVC_IMAGE_MODEL = os.getenv("CVC_IMAGE_MODEL", "gpt-image-2.5-flare").strip()
CVC_TRANSCRIBE_MODEL = os.getenv("CVC_TRANSCRIBE_MODEL", "codex-transcribe").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").strip().rstrip("/")
GROQ_TRANSCRIBE_MODEL = os.getenv("GROQ_TRANSCRIBE_MODEL", "whisper-large-v3-turbo").strip()
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot.sqlite3")
MODELS_CACHE_PATH = os.getenv("MODELS_CACHE_PATH", "data/models_cache.json")
CATALOG_TTL_SECONDS = max(60, int(os.getenv("CATALOG_TTL_SECONDS", "3600")))
LOG_PATH = os.getenv("LOG_PATH") or str(Path(DATABASE_PATH).expanduser().resolve().with_name("bot.log"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg")
HISTORY_LIMIT = 24
CHAT_TIMEOUT = max(30, int(os.getenv("CHAT_TIMEOUT", "180")))
CHAT_TIMEOUT_RETRIES = max(0, int(os.getenv("CHAT_TIMEOUT_RETRIES", "1")))
HEARTBEAT_SECONDS = max(4.0, float(os.getenv("HEARTBEAT_SECONDS", "8")))
STT_TIMEOUT = max(30, int(os.getenv("STT_TIMEOUT", "180")))
STT_RETRIES = max(0, int(os.getenv("STT_RETRIES", "1")))
STT_RATE_LIMIT_ATTEMPTS = max(1, int(os.getenv("STT_RATE_LIMIT_ATTEMPTS", "5")))
IMAGE_TIMEOUT = 180
WEB_TIMEOUT = 20
MAX_PENDING_PER_CHAT = max(1, int(os.getenv("MAX_PENDING_PER_CHAT", "8")))
ALBUM_WAIT_SECONDS = max(0.2, float(os.getenv("ALBUM_WAIT_SECONDS", "0.8")))
MAX_STORED_FILES = max(1, int(os.getenv("MAX_STORED_FILES", "20")))
SOURCE_TEXT_LIMIT = 80_000

_LOGGING_CONFIGURED = False


def allowed_user_ids() -> set[int]:
    return {
        int(item.strip())
        for item in os.getenv("ALLOWED_USER_IDS", "").split(",")
        if item.strip()
    }


def require_secrets() -> None:
    missing = [
        name
        for name, value in (
            ("TELEGRAM_BOT_TOKEN", TELEGRAM_BOT_TOKEN),
            ("CVC_API_KEY", CVC_API_KEY),
        )
        if not value
    ]
    if missing:
        raise RuntimeError("Set " + ", ".join(missing) + " in .env")


def configure_logging() -> Path:
    global _LOGGING_CONFIGURED
    path = Path(LOG_PATH).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, LOG_LEVEL, logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    root = logging.getLogger()
    if _LOGGING_CONFIGURED:
        root.setLevel(level)
        return path
    root.setLevel(level)
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    root.addHandler(stream)
    file_handler = RotatingFileHandler(
        path, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    _LOGGING_CONFIGURED = True
    logging.getLogger(__name__).info("Logging to %s", path)
    return path
