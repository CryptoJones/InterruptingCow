# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Aaron K. Clark
"""Credential resolution.

The Telegram Bot API needs two values:

  - **bot_token**: from @BotFather when you create the bot.
    Format: ``<digits>:<alphanumeric>``.
  - **chat_id**: the numeric ID of the chat the bot should send to.
    Usually negative for group/channel, positive for direct messages.
    Easiest way to find yours: send your bot any message, then GET
    ``https://api.telegram.org/bot<TOKEN>/getUpdates`` and read
    ``result[0].message.chat.id``.

Resolution order (first match wins):

  1. CLI flags ``--bot-token`` / ``--chat-id``
  2. Environment variables ``TELEGRAM_BOT_TOKEN`` / ``TELEGRAM_CHAT_ID``
  3. JSON config file (``--config PATH``, env ``INTERRUPTINGCOW_CONFIG``,
     or the default ``~/.config/interruptingcow/config.json``)

Missing either credential is a clean exit-2 error with a pointer at the
options above — never a stack trace.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_CONFIG_PATH = Path("~/.config/interruptingcow/config.json").expanduser()


@dataclass(frozen=True)
class Credentials:
    """Resolved Telegram credentials."""

    bot_token: str
    chat_id: str  # str not int — Telegram accepts both, and channels use @-prefixed strings

    def __post_init__(self) -> None:
        if not self.bot_token:
            raise ValueError("bot_token is empty")
        if not self.chat_id:
            raise ValueError("chat_id is empty")
        if ":" not in self.bot_token:
            # Bot tokens are always `<digits>:<alphanumeric>`.
            raise ValueError("bot_token doesn't look like a Telegram bot token (no ':' separator)")


def resolve_credentials(
    cli_bot_token: str | None = None,
    cli_chat_id: str | None = None,
    config_path: str | Path | None = None,
) -> Credentials:
    """Look up the bot token + chat id following the documented order.

    Args:
        cli_bot_token: Value of `--bot-token` if the operator passed it.
        cli_chat_id: Value of `--chat-id` if the operator passed it.
        config_path: Override the config file location. Falls back to the
            env var ``INTERRUPTINGCOW_CONFIG`` and then the default path.

    Returns:
        A validated ``Credentials`` instance.

    Raises:
        ValueError: If either credential can't be found through any source.
    """
    bot_token = cli_bot_token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = cli_chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")

    if not (bot_token and chat_id):
        path = Path(
            config_path
            or os.environ.get("INTERRUPTINGCOW_CONFIG")
            or DEFAULT_CONFIG_PATH
        ).expanduser()
        if path.is_file():
            try:
                cfg = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise ValueError(f"config file {path} is not valid JSON: {e}") from e
            if not isinstance(cfg, dict):
                raise ValueError(f"config file {path} must be a JSON object at the top level")
            bot_token = bot_token or str(
                cfg.get("bot_token") or cfg.get("telegram_bot_token") or ""
            )
            chat_id = chat_id or str(
                cfg.get("chat_id") or cfg.get("telegram_chat_id") or ""
            )

    if not bot_token:
        raise ValueError(
            "bot_token not set. Pass --bot-token, set TELEGRAM_BOT_TOKEN, or put 'bot_token' "
            "in ~/.config/interruptingcow/config.json. Get a token from @BotFather on Telegram."
        )
    if not chat_id:
        raise ValueError(
            "chat_id not set. Pass --chat-id, set TELEGRAM_CHAT_ID, or put 'chat_id' "
            "in ~/.config/interruptingcow/config.json. Find yours by sending your bot a "
            "message then GET https://api.telegram.org/bot<TOKEN>/getUpdates."
        )

    return Credentials(bot_token=bot_token, chat_id=chat_id)
