# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Aaron K. Clark
"""Tests for credential resolution."""

from __future__ import annotations

import json

import pytest

from interruptingcow.config import resolve_credentials

# ---- CLI wins ----


def test_cli_args_win_over_env(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "env:badtoken")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    creds = resolve_credentials(cli_bot_token="123:cli", cli_chat_id="42")
    assert creds.bot_token == "123:cli"
    assert creds.chat_id == "42"


def test_env_used_when_cli_unset(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:env-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "55")
    creds = resolve_credentials()
    assert creds.bot_token == "123:env-token"
    assert creds.chat_id == "55"


# ---- Config file ----


def test_config_file_loaded_when_env_unset(tmp_path, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"bot_token": "123:cfg-token", "chat_id": "77"}), encoding="utf-8")
    creds = resolve_credentials(config_path=cfg)
    assert creds.bot_token == "123:cfg-token"
    assert creds.chat_id == "77"


def test_config_file_accepts_telegram_prefixed_keys(tmp_path, monkeypatch):
    """Some operators prefer to write the keys exactly as the env-var names.
    Both shapes work."""
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    cfg = tmp_path / "config.json"
    cfg.write_text(
        json.dumps({"telegram_bot_token": "999:alt-token", "telegram_chat_id": "11"}),
        encoding="utf-8",
    )
    creds = resolve_credentials(config_path=cfg)
    assert creds.bot_token == "999:alt-token"
    assert creds.chat_id == "11"


def test_config_file_invalid_json_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    cfg = tmp_path / "config.json"
    cfg.write_text("not json{", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        resolve_credentials(config_path=cfg)


# ---- Missing credentials ----


def test_missing_bot_token_raises(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.delenv("INTERRUPTINGCOW_CONFIG", raising=False)
    with pytest.raises(ValueError, match="bot_token not set"):
        resolve_credentials(config_path="/nonexistent/path.json", cli_chat_id="42")


def test_missing_chat_id_raises(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.delenv("INTERRUPTINGCOW_CONFIG", raising=False)
    with pytest.raises(ValueError, match="chat_id not set"):
        resolve_credentials(config_path="/nonexistent/path.json", cli_bot_token="123:t")


def test_bot_token_must_contain_colon(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    # No colon → not a valid Telegram token shape.
    with pytest.raises(ValueError, match="doesn't look like"):
        resolve_credentials(cli_bot_token="no-colon-token", cli_chat_id="1")
