#!/usr/bin/env python3
"""Send a daily 10-question SWE architecture quiz via Telegram polls."""

from __future__ import annotations

import json
import os
import random
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import requests

SGT = timezone(timedelta(hours=8))
QUESTIONS_PER_DAY = 10
QUESTIONS_PATH = Path(__file__).resolve().parent / "questions.json"
TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


def load_questions(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or len(data) < QUESTIONS_PER_DAY:
        raise ValueError(f"Need at least {QUESTIONS_PER_DAY} questions in {path}")
    for i, q in enumerate(data):
        for key in ("id", "category", "question", "options", "answer", "explanation"):
            if key not in q:
                raise ValueError(f"Question index {i} missing field: {key}")
        if q["answer"] not in q["options"]:
            raise ValueError(f"Question {q['id']}: answer not in options")
        if not (2 <= len(q["options"]) <= 10):
            raise ValueError(f"Question {q['id']}: need 2-10 options")
        if len(q["question"]) > 300:
            raise ValueError(f"Question {q['id']}: question too long for Telegram")
        for opt in q["options"]:
            if len(opt) > 100:
                raise ValueError(f"Question {q['id']}: option too long: {opt!r}")
        if len(q["explanation"]) > 200:
            raise ValueError(f"Question {q['id']}: explanation too long")
    return data


def today_seed() -> str:
    return datetime.now(SGT).strftime("%Y-%m-%d")


def pick_daily_questions(questions: list[dict[str, Any]], seed: str) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    selected = rng.sample(questions, QUESTIONS_PER_DAY)
    prepared: list[dict[str, Any]] = []
    for q in selected:
        options = list(q["options"])
        rng.shuffle(options)
        prepared.append(
            {
                **q,
                "options": options,
                "correct_option_id": options.index(q["answer"]),
            }
        )
    return prepared


def telegram_request(token: str, method: str, payload: dict[str, Any]) -> dict[str, Any]:
    url = TELEGRAM_API.format(token=token, method=method)
    response = requests.post(url, json=payload, timeout=30)
    data = response.json()
    if not response.ok or not data.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {data}")
    return data


def build_explanation(question: dict[str, Any]) -> str:
    """Include the correct answer in the explanation (max 200 chars).

    Telegram shows this after a wrong answer or when you tap the 💡 icon.
    Native quiz UIs do not always make the correct option obvious.
    """
    prefix = f"Answer: {question['answer']}. "
    body = question["explanation"].strip()
    text = prefix + body
    if len(text) <= 200:
        return text
    # Prefer keeping the answer if we must truncate
    room = 200 - len(prefix)
    if room < 1:
        return f"Answer: {question['answer']}"[:200]
    return prefix + body[: room - 1].rstrip() + "…"


def send_intro(token: str, chat_id: str, seed: str, categories: list[str]) -> None:
    unique_cats = sorted(set(categories))
    text = (
        f"🧠 *SWE Architecture Quiz* — {seed}\n\n"
        f"10 questions covering: {', '.join(unique_cats)}\n"
        f"You can change your answer if wrong. "
        f"Tap 💡 after answering to see the correct answer + explanation."
    )
    telegram_request(
        token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_notification": False,
        },
    )


def send_quiz_poll(token: str, chat_id: str, index: int, question: dict[str, Any]) -> None:
    payload = {
        "chat_id": chat_id,
        "question": f"Q{index}/{QUESTIONS_PER_DAY} [{question['category']}]\n{question['question']}",
        "options": question["options"],
        "type": "quiz",
        # Prefer new array field; keep singular for older Bot API compatibility
        "correct_option_ids": [question["correct_option_id"]],
        "correct_option_id": question["correct_option_id"],
        "is_anonymous": True,
        # Default for quizzes is False — without this you get one locked attempt
        "allows_revoting": True,
        "explanation": build_explanation(question),
    }
    # Telegram question limit is 300 chars total
    if len(payload["question"]) > 300:
        payload["question"] = question["question"][:300]
    telegram_request(token, "sendPoll", payload)


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID", file=sys.stderr)
        return 1

    seed = os.environ.get("QUIZ_SEED", "").strip() or today_seed()
    questions = load_questions(QUESTIONS_PATH)
    daily = pick_daily_questions(questions, seed)

    print(f"Sending {len(daily)} questions for {seed} (bank size={len(questions)})")
    send_intro(token, chat_id, seed, [q["category"] for q in daily])
    time.sleep(1)

    for i, q in enumerate(daily, start=1):
        send_quiz_poll(token, chat_id, i, q)
        print(f"  sent Q{i}: {q['id']} ({q['category']})")
        # Avoid Telegram flood limits
        time.sleep(1.2)

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
