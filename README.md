# SWE Architecture Quiz Bot

Daily Telegram quiz that sends **10 multiple-choice questions** on software engineering architecture concepts. Scheduled via GitHub Actions at **7:00 AM SGT**.

## Topics

Postgres, MongoDB, Redis, MinIO, Qdrant, Elasticsearch, load balancing, API design, frontend architecture, SSE, WebSockets, background jobs, RAG, agentic workflows, and general system design.

Question bank: **180** items in [`questions.json`](questions.json). Options are length-balanced so the correct answer is harder to guess by size alone. The daily set is shuffled with a date seed (SGT).

## Setup

### 1. Create a Telegram bot

1. Message [@BotFather](https://t.me/BotFather) → `/newbot`
2. Copy the bot token
3. Start a chat with your bot (send `/start`)
4. Get your chat ID:
   ```bash
   curl "https://api.telegram.org/bot<TOKEN>/getUpdates"
   ```
   Use the `chat.id` value from the response.

### 2. Add GitHub secrets

In this repo → **Settings → Secrets and variables → Actions**:

| Secret               | Value            |
| -------------------- | ---------------- |
| `TELEGRAM_BOT_TOKEN` | Bot token        |
| `TELEGRAM_CHAT_ID`   | Your chat ID     |

### 3. Enable Actions

Ensure GitHub Actions are enabled for the repo. The workflow lives at [`.github/workflows/daily-quiz.yml`](.github/workflows/daily-quiz.yml).

- **Schedule:** `0 23 * * *` UTC (= **7:00 AM SGT**)
- **Manual run:** Actions → *Daily SWE Architecture Quiz* → *Run workflow*

## Local test

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export TELEGRAM_BOT_TOKEN="..."
export TELEGRAM_CHAT_ID="..."
python send_quiz.py
```

Optional fixed seed:

```bash
QUIZ_SEED=2026-03-18 python send_quiz.py
```

## Project layout

| Path | Purpose |
| ---- | ------- |
| `questions.json` | Question bank (source of truth) |
| `send_quiz.py` | Selects 10 questions and sends Telegram quiz polls |
| `build_questions.py` | Regenerates `questions.json` from the embedded bank |
| `.github/workflows/daily-quiz.yml` | Daily / manual runner |

## How it works

1. Actions checks out the repo and installs dependencies
2. `send_quiz.py` loads the bank and picks 10 questions using today's SGT date as the RNG seed
3. Option order is shuffled per question
4. An intro message plus 10 Telegram **quiz** polls are sent (revoting allowed; 💡 shows answer + explanation)
