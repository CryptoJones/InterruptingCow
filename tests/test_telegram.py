# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Aaron K. Clark
"""Tests for the Telegram client.

We patch out the real HTTP call so the test suite never touches the
network or burns Aaron's bot's rate limit.
"""

from __future__ import annotations

import io
import json
import urllib.error

import pytest

from interruptingcow.telegram import (
    MAX_TEXT_LENGTH,
    TELEGRAM_API_BASE,
    TelegramError,
    send_message,
)


class _FakeResponse:
    def __init__(self, payload: dict):
        self._body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self) -> bytes:
        return self._body


class _FakeOpener:
    """Stand-in for urllib opener — captures the request, returns canned data."""

    def __init__(self, payload: dict, raise_exc: Exception | None = None):
        self._payload = payload
        self._raise = raise_exc
        self.captured_url: str | None = None
        self.captured_body: dict | None = None
        self.captured_headers: dict | None = None

    def open(self, req, timeout=None):
        self.captured_url = req.full_url
        self.captured_body = json.loads(req.data.decode("utf-8")) if req.data else None
        self.captured_headers = dict(req.headers)
        if self._raise:
            raise self._raise
        return _FakeResponse(self._payload)


_OK = {"ok": True, "result": {"message_id": 99, "text": "hi"}}


# ---- Happy path ----


def test_send_message_posts_to_correct_url():
    op = _FakeOpener(_OK)
    send_message("123:abc", "42", "hello", _opener=op)
    assert op.captured_url == f"{TELEGRAM_API_BASE}/bot123:abc/sendMessage"


def test_send_message_passes_chat_id_and_text():
    op = _FakeOpener(_OK)
    send_message("123:abc", "42", "hello world", _opener=op)
    assert op.captured_body["chat_id"] == "42"
    assert op.captured_body["text"] == "hello world"


def test_send_message_silent_sets_disable_notification():
    op = _FakeOpener(_OK)
    send_message("123:abc", "42", "x", silent=True, _opener=op)
    assert op.captured_body["disable_notification"] is True


def test_send_message_default_is_not_silent():
    op = _FakeOpener(_OK)
    send_message("123:abc", "42", "x", _opener=op)
    assert op.captured_body["disable_notification"] is False


def test_send_message_user_agent_set():
    op = _FakeOpener(_OK)
    send_message("123:abc", "42", "x", _opener=op)
    # urllib capitalises header names; check case-insensitively.
    headers_lc = {k.lower(): v for k, v in op.captured_headers.items()}
    assert "interruptingcow" in headers_lc["user-agent"].lower()


def test_send_message_returns_result_dict():
    op = _FakeOpener(_OK)
    result = send_message("123:abc", "42", "x", _opener=op)
    assert result == {"message_id": 99, "text": "hi"}


# ---- Truncation ----


def test_send_message_truncates_over_4096_chars():
    op = _FakeOpener(_OK)
    big = "x" * (MAX_TEXT_LENGTH + 100)
    send_message("123:abc", "42", big, _opener=op)
    sent = op.captured_body["text"]
    assert len(sent) == MAX_TEXT_LENGTH
    assert sent.endswith("…(truncated)")


def test_send_message_does_not_truncate_when_under_limit():
    op = _FakeOpener(_OK)
    send_message("123:abc", "42", "x" * 100, _opener=op)
    assert op.captured_body["text"] == "x" * 100


# ---- Error paths ----


def test_send_message_rejects_empty_text():
    op = _FakeOpener(_OK)
    with pytest.raises(TelegramError, match="empty"):
        send_message("123:abc", "42", "   ", _opener=op)


def test_send_message_raises_on_ok_false():
    op = _FakeOpener({"ok": False, "description": "chat not found"})
    with pytest.raises(TelegramError, match="chat not found"):
        send_message("123:abc", "42", "x", _opener=op)


def test_send_message_raises_on_http_error():
    err = urllib.error.HTTPError(
        "https://api.telegram.org/bot/sendMessage",
        401,
        "Unauthorized",
        {},
        io.BytesIO(json.dumps({"ok": False, "description": "Unauthorized"}).encode()),
    )
    op = _FakeOpener({}, raise_exc=err)
    with pytest.raises(TelegramError, match="401"):
        send_message("123:abc", "42", "x", _opener=op)


def test_send_message_raises_on_network_error():
    err = urllib.error.URLError("name resolution failed")
    op = _FakeOpener({}, raise_exc=err)
    with pytest.raises(TelegramError, match="network error"):
        send_message("123:abc", "42", "x", _opener=op)


def test_send_message_raises_when_response_missing_result():
    # `ok: true` but no `result` field — pathological but worth handling.
    op = _FakeOpener({"ok": True})
    with pytest.raises(TelegramError, match="missing 'result'"):
        send_message("123:abc", "42", "x", _opener=op)
