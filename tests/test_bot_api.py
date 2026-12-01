from pathlib import Path

from config import _normalize_bot_api_url


def test_normalize_bot_api_url():
    assert _normalize_bot_api_url("http://127.0.0.1:8081/bot{0}/{1}", "api") == "http://127.0.0.1:8081/bot{0}/{1}"
    assert _normalize_bot_api_url("http://127.0.0.1:8081/bot", "api") == "http://127.0.0.1:8081/bot{0}/{1}"
    assert _normalize_bot_api_url("http://127.0.0.1:8081", "api") == "http://127.0.0.1:8081/bot{0}/{1}"
    assert _normalize_bot_api_url("http://127.0.0.1:8081", "file") == "http://127.0.0.1:8081/file/bot{0}/{1}"
    assert _normalize_bot_api_url("", "api") is None
