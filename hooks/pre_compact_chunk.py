#!/usr/bin/env python3
"""
RLM Hook PreCompact - protect memory before context compaction.

ABOUTME: Holds back a compaction, manual or automatic, until this session has a
ABOUTME: recent rlm_chunk(), then tells the summary what it must keep.

- MANUAL /compact: blocked (exit 2) without a chunk of this session younger than
  FRESH_MINUTES. The user reads the message, asks for a chunk, re-runs /compact.
- AUTO-compact: blocked the same way. Nobody reads stderr there, so a pending file
  makes compact_nudge.py ask Claude to save; the next attempt then passes. Claude
  Code skips a blocked proactive compaction and carries on; it retries by itself.
  A safety valve (compact_guard.must_let_through) stops blocking long before the
  model's limit. Set "block_auto_compact": false in session_trace.json to only
  guard the manual command.
- IDLE compaction (a session left alone for about an hour) also arrives as "auto".
  It is held back the same way, and compact_wake.py wakes Claude to save. Claude
  Code compacts at the next idle period, if the chunk is still up to date.
- Subagents are never blocked: they have no memory to save.

When compaction goes ahead, stdout becomes instructions for its summary: keep the
user's answers and decisions verbatim, and name the chunks to reread.

No branch ever creates a chunk: chunking stays a deliberate act.

Language: set RLM_LANG=fr for French, ja for Japanese (default: English).
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compact_guard as guard
from i18n import t
from session_common import append_event, load_config, read_payload, trace_path

LISTED_CHUNKS = 8


def format_age(age: float) -> str:
    return t("compact_age_never") if age == float("inf") else f"{age:.0f} min"


def let_through(payload: dict, outcome: str) -> None:
    session_id = payload.get("session_id", "")
    guard.clear_pending(session_id)
    append_event(payload, {"type": "compact", "trigger": payload.get("trigger"), "outcome": outcome})
    text = t("compact_summary_instructions")
    chunks = [e["chunk_id"] for e in guard.session_chunks(session_id) if e.get("chunk_id")]
    if chunks:
        text += "\n" + t("compact_summary_chunks").format(ids=", ".join(chunks[-LISTED_CHUNKS:]))
    print(text)


def hold_idle(payload: dict, age: float, tokens: int) -> bool:
    """Hold back the compaction of an idle session. False after MAX_WAKES in vain."""
    session_id = payload.get("session_id", "")
    pending = guard.load_pending(session_id) or {}
    wakes = pending.get("wakes", 0)
    if wakes >= guard.MAX_WAKES:
        return False
    append_event(payload, {"type": "compact", "trigger": "idle", "outcome": "held", "tokens": tokens})
    guard.save_pending(session_id, {"idle": True, "wakes": wakes + 1, "held_t": time.time(),
                                    "age": format_age(age)})
    return True


def hold_auto(payload: dict, age: float, tokens: int) -> bool:
    """Record a held-back automatic compaction. False when it must go through."""
    session_id = payload.get("session_id", "")
    pending = guard.load_pending(session_id)
    if pending is None or pending.get("idle"):
        pending = {"first_t": time.time(), "first_tokens": tokens, "attempts": 0}
        append_event(payload, {"type": "compact", "trigger": "auto", "outcome": "held", "tokens": tokens})
    if guard.must_let_through(pending, tokens):
        return False
    pending["attempts"] += 1
    pending["age"] = format_age(age)
    guard.save_pending(session_id, pending)
    return True


def main() -> int:
    payload = read_payload()
    session_id = payload.get("session_id", "")
    if payload.get("agent_id") or trace_path(session_id) is None:
        return 0                       # a subagent, or no session to remember the block for

    tokens, reply_t, activity_t = guard.read_context(payload.get("transcript_path"))
    age = guard.chunk_age_minutes(session_id, at=reply_t)
    if age <= guard.FRESH_MINUTES:
        let_through(payload, "saved")
        return 0

    header = t("compact_blocked_header").format(age=format_age(age))
    if payload.get("trigger") == "manual":
        sys.stderr.write(
            f"[RLM] {header}\n\n{t('compact_body')}\n"
            f"{t('compact_relaunch').format(minutes=guard.FRESH_MINUTES)}\n"
        )
        return 2

    idle = activity_t and time.time() - activity_t >= guard.IDLE_MINUTES * 60
    hold = hold_idle if idle else hold_auto
    if load_config()["block_auto_compact"] and hold(payload, age, tokens):
        sys.stderr.write(f"[RLM] {header}\n")
        return 2
    let_through(payload, "unsaved")
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as exc:           # never trap a session on a bug of ours
        sys.stderr.write(f"[RLM] pre_compact_chunk: {exc!r}\n")
        code = 0
    sys.exit(code)
