import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telebot.asyncio_helper import ApiTelegramException

from bot.media import (
    album_payload, batch_status_label, download_file, incoming_media_summary,
    resolve_api_file, status_label, user_payload, zip_to_content,
)
from llm.archive import build_zip


def test_incoming_media_summary_audio():
    message = SimpleNamespace(
        voice=None,
        audio=SimpleNamespace(
            file_id="AgFILE",
            file_size=34_567_890,
            duration=3600,
            file_name="hour.m4a",
            mime_type="audio/mp4",
        ),
        video_note=None,
        video=None,
        document=None,
        photo=None,
    )
    text = incoming_media_summary(message)
    assert "file_id=AgFILE" in text
    assert "file_size=34567890" in text
    assert "duration=3600" in text
    assert "name=hour.m4a" in text


def test_incoming_media_summary_text_empty():
    message = SimpleNamespace(
        voice=None, audio=None, video_note=None, video=None, document=None, photo=None,
    )
    assert incoming_media_summary(message) == ""


def test_voice_status_label():
    message = SimpleNamespace(
        voice=object(),
        audio=None,
        video_note=None,
        photo=None,
        document=None,
    )
    assert status_label(message) == "Слушаю голос…"


def test_video_note_status_label():
    message = SimpleNamespace(
        voice=None,
        audio=None,
        video_note=object(),
        photo=None,
        document=None,
    )
    assert status_label(message) == "Слушаю кружок…"


def test_album_status_label():
    photo = SimpleNamespace(
        voice=None, audio=None, video_note=None, photo=object(), document=None, media_group_id="g",
    )
    assert "альбом" in batch_status_label([photo, photo]).lower()


def test_zip_to_content_reads_text():
    _name, data = build_zip([("note.txt", "привет".encode("utf-8"))])
    text = zip_to_content(data, "note.zip", "посмотри", "gpt-6-luna")
    assert "посмотри" in text
    assert "привет" in text


def test_album_payload_one_caption_all_photos():
    async def scenario():
        first = SimpleNamespace(
            caption="что на фото",
            text=None,
            photo=[SimpleNamespace(file_id="a")],
            document=None,
            video=None,
            video_note=None,
            media_group_id="g",
        )
        second = SimpleNamespace(
            caption=None,
            text=None,
            photo=[SimpleNamespace(file_id="b")],
            document=None,
            video=None,
            video_note=None,
            media_group_id="g",
        )
        tg = AsyncMock()
        with patch("bot.media.download_file", new=AsyncMock(side_effect=[
            (b"img-a", "a.jpg"),
            (b"img-b", "b.jpg"),
        ])):
            with patch("bot.media.supports_vision", return_value=True):
                content = await album_payload(tg, [first, second], "gpt-6-luna")
        assert isinstance(content, list)
        texts = [part["text"] for part in content if part.get("type") == "text"]
        assert any("что на фото" in item for item in texts)
        assert sum(part.get("type") == "image_url" for part in content) == 2
        assert "Опиши изображение" not in "".join(texts)

    asyncio.run(scenario())


def test_video_note_extracts_audio_then_transcribes():
    async def scenario():
        message = SimpleNamespace(
            caption=None,
            text=None,
            video=None,
            video_note=SimpleNamespace(file_id="vn", duration=12),
            voice=None,
            audio=None,
            photo=None,
            document=None,
        )
        with patch("bot.media.download_file", new=AsyncMock(return_value=(b"mp4-bytes", "file.mp4"))):
            with patch("bot.media._transcriber.extract_audio", return_value=(b"OggS", ".ogg")) as extract:
                with patch("bot.media._transcriber.transcribe", return_value="привет из кружка") as transcribe:
                    content = await user_payload(AsyncMock(), message, "gpt-6-luna")
        extract.assert_called_once_with(b"mp4-bytes", ".mp4")
        transcribe.assert_called_once_with(b"OggS", ".ogg", 12)
        assert content == "Кружок: привет из кружка"

    asyncio.run(scenario())


def test_resolve_api_file_maps_container_path(tmp_path, monkeypatch):
    token_dir = tmp_path / "token" / "documents"
    token_dir.mkdir(parents=True)
    target = token_dir / "file.mp3"
    target.write_bytes(b"x")
    monkeypatch.setattr("bot.media.BOT_API_DATA_DIR", tmp_path)
    monkeypatch.setattr("bot.media.CONTAINER_API_DIR", Path("/var/lib/telegram-bot-api"))
    found = resolve_api_file("/var/lib/telegram-bot-api/token/documents/file.mp3")
    assert found == target


def test_download_file_reads_local_disk(tmp_path):
    stored = tmp_path / "file.mp3"
    stored.write_bytes(b"audio-bytes")
    tg = AsyncMock()
    tg.get_file = AsyncMock(return_value=SimpleNamespace(file_path=str(stored)))

    async def scenario():
        data, name = await download_file(tg, "id")
        assert data == b"audio-bytes"
        assert name == "file.mp3"
        tg.download_file.assert_not_called()

    asyncio.run(scenario())


def test_download_file_too_big_is_user_error():
    tg = AsyncMock()
    tg.get_file = AsyncMock(side_effect=ApiTelegramException(
        "getFile", None,
        {"error_code": 400, "description": "Bad Request: file is too big"},
    ))

    async def scenario():
        try:
            await download_file(tg, "id")
        except RuntimeError as exc:
            assert "слишком большой" in str(exc)
        else:
            raise AssertionError("expected RuntimeError")

    asyncio.run(scenario())
