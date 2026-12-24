"""Parse LongMemEval-S and materialize a markdown store: one file per session."""
from __future__ import annotations
import json, os

def load_questions(path: str) -> list[dict]:
    with open(path) as f:
        return json.load(f)

def by_id(questions: list[dict]) -> dict[str, dict]:
    return {q["question_id"]: q for q in questions}

def session_markdown(session: list[dict], date: str | None) -> str:
    lines = []
    if date:
        lines.append(f"session date: {date}\n")
    for turn in session:
        role = turn.get("role", "user")
        content = (turn.get("content") or "").strip()
        lines.append(f"- {role}: {content}")
    return "\n".join(lines) + "\n"

def build_store(q: dict, out_dir: str) -> int:
    """Write one markdown file per session. Returns number of files written."""
    os.makedirs(out_dir, exist_ok=True)
    dates = q.get("haystack_dates") or [None] * len(q["haystack_sessions"])
    n = 0
    for i, session in enumerate(q["haystack_sessions"]):
        date = dates[i] if i < len(dates) else None
        text = session_markdown(session, date)
        with open(os.path.join(out_dir, f"session_{i:03d}.md"), "w") as f:
            f.write(text)
        n += 1
    return n

def build_stores(questions: list[dict], stores_root: str) -> None:
    for q in questions:
        build_store(q, os.path.join(stores_root, q["question_id"]))
