# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Aaron K. Clark
"""Tests for the CLI surface."""

from __future__ import annotations

import io
from unittest.mock import patch

import pytest

from interruptingcow import cli

# ---- argparse + severity ----


def _stdin(text: str = "") -> io.StringIO:
    s = io.StringIO(text)
    # Simulate a non-tty (piped) stdin so the CLI knows to read it.
    s.isatty = lambda: False  # type: ignore[method-assign]
    return s


@patch("interruptingcow.cli.send_message")
def test_cli_default_severity_prepends_info_emoji(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    rc = cli.main(["hello"], _stdin=_stdin())
    assert rc == 0
    args, kwargs = mock_send.call_args
    assert args[2].startswith("✅ ")
    assert args[2] == "✅ hello"


@patch("interruptingcow.cli.send_message")
def test_cli_severity_warning(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cli.main(["--severity", "warning", "low disk"], _stdin=_stdin())
    assert mock_send.call_args.args[2] == "⚠️ low disk"


@patch("interruptingcow.cli.send_message")
def test_cli_severity_critical(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cli.main(["--severity", "critical", "POD ON FIRE"], _stdin=_stdin())
    assert mock_send.call_args.args[2] == "🚨 POD ON FIRE"


@patch("interruptingcow.cli.send_message")
def test_cli_silent_flag_passes_through(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cli.main(["--silent", "hi"], _stdin=_stdin())
    assert mock_send.call_args.kwargs["silent"] is True


@patch("interruptingcow.cli.send_message")
def test_cli_default_is_not_silent(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cli.main(["hi"], _stdin=_stdin())
    assert mock_send.call_args.kwargs["silent"] is False


# ---- Body resolution ----


@patch("interruptingcow.cli.send_message")
def test_cli_reads_body_from_stdin_when_text_is_dash(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cli.main(["-"], _stdin=_stdin("body from stdin\n"))
    assert mock_send.call_args.args[2] == "✅ body from stdin"


@patch("interruptingcow.cli.send_message")
def test_cli_reads_body_from_stdin_when_no_arg_and_piped(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    cli.main([], _stdin=_stdin("piped body"))
    assert mock_send.call_args.args[2] == "✅ piped body"


def test_cli_errors_when_no_body_and_no_stdin(capsys, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    # tty-like stdin (isatty() True) means no piped input.
    s = io.StringIO("")
    s.isatty = lambda: True  # type: ignore[method-assign]
    rc = cli.main([], _stdin=s)
    assert rc == 2
    assert "no message body" in capsys.readouterr().err


def test_cli_errors_when_dash_with_empty_stdin(capsys, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    rc = cli.main(["-"], _stdin=_stdin(""))
    assert rc == 2
    assert "stdin was empty" in capsys.readouterr().err


# ---- Credentials surface ----


def test_cli_missing_token_returns_clean_exit_2(capsys, monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.delenv("INTERRUPTINGCOW_CONFIG", raising=False)
    rc = cli.main(["hi", "--config", "/nonexistent/path.json"], _stdin=_stdin())
    assert rc == 2
    err = capsys.readouterr().err
    assert "bot_token" in err


@patch("interruptingcow.cli.send_message")
def test_cli_cli_flags_override_env(mock_send, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "99:env-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    cli.main(
        ["--bot-token", "11:cli-token", "--chat-id", "22", "hi"],
        _stdin=_stdin(),
    )
    args = mock_send.call_args.args
    assert args[0] == "11:cli-token"
    assert args[1] == "22"


# ---- Error paths from the Telegram layer ----


@patch("interruptingcow.cli.send_message")
def test_cli_telegram_error_returns_exit_3(mock_send, capsys, monkeypatch):
    from interruptingcow.telegram import TelegramError

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    mock_send.side_effect = TelegramError("chat not found")
    rc = cli.main(["hi"], _stdin=_stdin())
    assert rc == 3
    assert "chat not found" in capsys.readouterr().err


# ---- Version ----


def test_cli_version_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0
