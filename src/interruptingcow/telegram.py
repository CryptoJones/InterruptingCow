# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Aaron K. Clark
"""Telegram Bot API client — just enough to POST a single message.

Stdlib-only (urllib). One function:

    send_message(bot_token, chat_id, text, *, silent=False, timeout=10.0) -> dict

Returns the parsed `result` field on success. Raises `TelegramError` on
any non-200 response or non-success payload.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

TELEGRAM_API_BASE = "https://api.telegram.org"

# Telegram's documented per-message text limit is 4096 chars.
MAX_TEXT_LENGTH = 4096


class TelegramError(RuntimeError):
    """Raised when the Telegram API call fails or returns success=false."""


def send_message(
    bot_token: str,
    chat_id: str,
    text: str,
    *,
    silent: bool = False,
    timeout: float = 10.0,
    _opener: urllib.request.OpenerDirector | None = None,
) -> dict:
    """POST ``text`` to ``chat_id`` via the bot identified by ``bot_token``.

    Args:
        bot_token: Telegram bot token from @BotFather.
        chat_id: Numeric chat id (or @channel-name for channels).
        text: Message body. Truncated to ``MAX_TEXT_LENGTH`` with a
            trailing ``"…(truncated)"`` marker if longer.
        silent: When True, sends with ``disable_notification=True`` — the
            message arrives but doesn't make a sound or vibrate the phone.
            Useful for low-priority pings.
        timeout: Socket timeout in seconds (default 10).
        _opener: Inject a custom opener for tests. Production callers
            should leave this as None.

    Returns:
        The ``result`` dict from Telegram's response (contains message_id,
        chat, date, text, etc.).

    Raises:
        TelegramError: On HTTP error, network error, JSON parse error, or
            ``ok: false`` in the response body.
    """
    if not text.strip():
        raise TelegramError("text is empty (after stripping whitespace)")

    if len(text) > MAX_TEXT_LENGTH:
        # Reserve room for the truncation marker. Keep early content
        # because the front of the message usually has the headline.
        suffix = "…(truncated)"
        text = text[: MAX_TEXT_LENGTH - len(suffix)] + suffix

    url = f"{TELEGRAM_API_BASE}/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_notification": silent,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "InterruptingCow/0.1",
        },
    )
    opener = _opener or urllib.request.build_opener()
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        # Telegram returns JSON error bodies; surface them when present.
        try:
            err_body = e.read().decode("utf-8")
            err = json.loads(err_body)
            desc = err.get("description", err_body)
        except Exception:
            desc = str(e)
        raise TelegramError(f"HTTP {e.code} from Telegram: {desc}") from e
    except urllib.error.URLError as e:
        raise TelegramError(f"network error talking to Telegram: {e.reason}") from e

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as e:
        raise TelegramError(f"Telegram returned non-JSON: {body[:200]!r}") from e

    if not parsed.get("ok"):
        raise TelegramError(
            f"Telegram returned ok=false: {parsed.get('description', body)}"
        )

    result = parsed.get("result")
    if not isinstance(result, dict):
        raise TelegramError(f"Telegram response missing 'result' object: {parsed!r}")

    return result
