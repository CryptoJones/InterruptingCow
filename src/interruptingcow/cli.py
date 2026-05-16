# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Aaron K. Clark
"""argparse + main entry point.

Three severity decorations:

  --severity info       (default)     ✅ <text>
  --severity warning                  ⚠️ <text>
  --severity critical                 🚨 <text>

The emoji prefix is a cheap way to make the Telegram notification
glanceable from a lock screen. For low-priority pings, ``--silent``
suppresses the notification sound while still delivering the message.

stdin mode: if ``--`` is the text argument and there's data on stdin,
the body comes from stdin instead. Useful for ``some-command | moo --``.
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .config import resolve_credentials
from .telegram import TelegramError, send_message

SEVERITY_PREFIX = {
    "info": "✅",
    "warning": "⚠️",
    "critical": "🚨",
}


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="interruptingcow",
        description="Send a one-shot message to your Telegram bot.",
        epilog=(
            "Credentials come from CLI flags, env vars (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID), "
            "or ~/.config/interruptingcow/config.json — in that order."
        ),
    )
    p.add_argument(
        "text",
        nargs="?",
        default=None,
        help='Message body. Use "-" to read the body from stdin instead.',
    )
    p.add_argument(
        "--severity",
        choices=("info", "warning", "critical"),
        default="info",
        help="Prepend a severity emoji. Default: info (✅).",
    )
    p.add_argument(
        "--silent",
        action="store_true",
        help="Deliver the message without playing a notification sound on the phone.",
    )
    p.add_argument(
        "--bot-token",
        default=None,
        help="Override env / config bot token (TELEGRAM_BOT_TOKEN).",
    )
    p.add_argument(
        "--chat-id",
        default=None,
        help="Override env / config chat id (TELEGRAM_CHAT_ID).",
    )
    p.add_argument(
        "--config",
        default=None,
        help="Override config file path (default ~/.config/interruptingcow/config.json).",
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return p


def _read_text(args: argparse.Namespace, stdin) -> str:
    """Resolve the message body — argv, stdin, or both."""
    if args.text == "-":
        body = stdin.read()
        if not body.strip():
            raise SystemExit("error: --text was '-' but stdin was empty")
        return body.rstrip("\n")
    if args.text:
        return args.text
    # No positional arg AND stdin has data piped in → use stdin.
    if not stdin.isatty():
        body = stdin.read()
        if body.strip():
            return body.rstrip("\n")
    raise SystemExit(
        'error: no message body. Pass it as a positional arg, pipe via stdin, or use "-".'
    )


def main(argv: list[str] | None = None, *, _stdin=None) -> int:
    args = _build_parser().parse_args(argv)
    stdin = _stdin if _stdin is not None else sys.stdin

    try:
        text = _read_text(args, stdin)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 2

    try:
        creds = resolve_credentials(
            cli_bot_token=args.bot_token,
            cli_chat_id=args.chat_id,
            config_path=args.config,
        )
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    prefix = SEVERITY_PREFIX[args.severity]
    body = f"{prefix} {text}"

    try:
        send_message(
            creds.bot_token,
            creds.chat_id,
            body,
            silent=args.silent,
        )
    except TelegramError as e:
        print(f"error: {e}", file=sys.stderr)
        return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
