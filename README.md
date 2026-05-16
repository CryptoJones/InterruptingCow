# InterruptingCow

> *"Knock knock."*
> *"Who's there?"*
> *"Interrupting Cow."*
> *"Interrupting Co —"*
> *"MOO."*

A one-shot CLI that pings you on Telegram from any script, long-running
task, or [Claude Code](https://claude.com/claude-code) skill. Stdlib-only
at runtime — no `requests`, no `python-telegram-bot`, no transitive
dependency surprises in your `.venv`.

[![Tests](https://github.com/CryptoJones/InterruptingCow/actions/workflows/test.yml/badge.svg)](https://github.com/CryptoJones/InterruptingCow/actions/workflows/test.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg?logo=apache)](LICENSE)
[![Codeberg](https://img.shields.io/badge/Codeberg-CryptoJones%2FInterruptingCow-2185D0?logo=codeberg&logoColor=white)](https://codeberg.org/CryptoJones/InterruptingCow)
[![GitHub](https://img.shields.io/badge/GitHub-CryptoJones%2FInterruptingCow-181717?logo=github&logoColor=white)](https://github.com/CryptoJones/InterruptingCow)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-v0.1.0-orange)]()

> Mirrored on both [GitHub](https://github.com/CryptoJones/InterruptingCow) and
> [Codeberg](https://codeberg.org/CryptoJones/InterruptingCow). Issues filed on
> either are welcome; commits are pushed to both.

---

## Why this exists

The "Claude finished a long-running task — should we ping the operator?" problem comes up constantly:

- A RunPod training run finishes at 3am while you're asleep
- A pod's balance crosses a threshold and you need to decide what to do
- A scheduled deploy hits an unrecoverable error
- A long backup completes (or fails) overnight

A `claude -p "..."` ping is fine when you're still at the keyboard, but it's invisible if you've stepped away. **Telegram works because your phone is always within arm's reach.**

InterruptingCow is the smallest possible bridge from "shell command exit code" → "vibration in your pocket." One CLI, two entry points (`interruptingcow` and `moo`), zero runtime dependencies.

## Quick start

**Prereqs** (one-time, ~3 minutes):

1. Open Telegram. Search for [@BotFather](https://t.me/BotFather), tap **Start**, and send `/newbot`. Follow the prompts; you'll get a **bot token** that looks like `123456789:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`.
2. Find your **chat ID**: send your new bot any message (e.g. `/start`), then in a browser visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` and read `result[0].message.chat.id` — it's an integer.

**Install:**

```bash
pip install interruptingcow
```

Or from source:

```bash
git clone https://github.com/CryptoJones/InterruptingCow.git
cd InterruptingCow
pip install -e .
```

**Configure** — pick one:

```bash
# (a) env vars
export TELEGRAM_BOT_TOKEN='123456789:ABC...'
export TELEGRAM_CHAT_ID='999999999'

# (b) config file
mkdir -p ~/.config/interruptingcow
cat > ~/.config/interruptingcow/config.json <<'EOF'
{ "bot_token": "123456789:ABC...", "chat_id": "999999999" }
EOF
chmod 600 ~/.config/interruptingcow/config.json

# (c) CLI flags (least convenient; usable for tests / one-offs)
moo --bot-token '...' --chat-id '...' "hi"
```

**Use it:**

```bash
moo "training run finished"
moo --severity warning "balance below \$10"
moo --severity critical "POD ON FIRE — terminating now"
moo --silent "weekly cron complete"     # delivers without notification sound
long-running-command && moo "build done" || moo --severity critical "build FAILED"
some-script | moo -                      # body from stdin
```

## CLI reference

```
interruptingcow [text] [--severity LEVEL] [--silent]
                [--bot-token TOKEN] [--chat-id ID]
                [--config PATH]
```

| Flag | Default | Description |
|---|---|---|
| `text` | — | Message body. Use `-` to read body from stdin. Omit + pipe stdin = same thing. |
| `--severity` | `info` | `info` → `✅`, `warning` → `⚠️`, `critical` → `🚨`. Prefix prepended to the message. |
| `--silent` | off | Deliver without playing the phone's notification sound. |
| `--bot-token` | env / config | Override the bot token. |
| `--chat-id` | env / config | Override the chat id. |
| `--config` | `~/.config/interruptingcow/config.json` | Override config file path. |
| `--version` | — | Print version + exit. |
| `--help` | — | The full reference. |

Exit codes: `0` ok, `2` bad usage / missing credentials, `3` Telegram API error.

## Use in scripts

```bash
#!/usr/bin/env bash
set -euo pipefail
trap 'moo --severity critical "$(basename "$0") FAILED at line $LINENO"' ERR

# ... your script ...

moo "$(basename "$0") complete"
```

## Use as a Claude Code skill

There's a companion skill that wraps this CLI for triggering by phrases like "ping me on telegram when X finishes." See [claude-skill-InterruptingCow](https://github.com/CryptoJones/claude-skill-InterruptingCow).

## Limits

- Telegram caps a single message at **4096 characters**; longer bodies are truncated with `…(truncated)` appended.
- The Bot API rate limit is ~30 messages/second per bot, ~20/minute per chat for groups. One CLI invocation = one message; you'd have to hammer this in a tight loop to hit anything.
- This is one-way (Claude → human). No incoming-message handling.

## License

Apache 2.0. See [LICENSE](LICENSE).

Proudly Made in Nebraska. Go Big Red! 🌽 https://xkcd.com/2347/
