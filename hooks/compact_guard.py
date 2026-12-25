"""
RLM compact guard - state shared by pre_compact_chunk.py and compact_nudge.py.

ABOUTME: Per-session answer to two questions: how old is this session's last chunk,
ABOUTME: and is an automatic compaction currently held back, waiting for one?

Freshness comes from the session's own trace (sessions/<id>.jsonl, "chunk" events
written by reset_chunk_counter.py). It used to be one global timestamp, so a chunk
written in one session unlocked the /compact of every other session.

A held-back compaction is a small file, compact_pending/<session_id>.json. The
nudge hooks are registered behind a shell test on that directory, so they cost
nothing while no compaction is waiting.
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

from session_common import read_trace, rlm_home, trace_path

FRESH_MINUTES = 15

# How far past the first blocked attempt a session may grow before compaction is
# let through without a chunk: half of what is left before the model's limit,
# never more than MAX_GROWTH.
MAX_GROWTH = 80_000
MAX_ATTEMPTS = 40           # backstop when the transcript does not tell the size
MAX_ATTEMPTS_BLIND = 15

# A session is idle when nobody said anything for this long. Claude Code compacts it
# after about 55 minutes; it is woken to save at most MAX_WAKES times in a row.
IDLE_MINUTES = 30
MAX_WAKES = 2

TAIL_BYTES = 4_000_000


def session_chunks(session_id: str) -> list[dict]:
    """Chunks written by the session's main agent, oldest first."""
    path = trace_path(session_id)
    if path is None:
        return []
    return [e for e in read_trace(path) if e.get("type") == "chunk" and not e.get("agent_id")]


def read_context(transcript_path: str | None) -> tuple[int, float, float]:
    """(tokens, reply_t, activity_t) of the main agent, read from the transcript.

    tokens: context size at the last reply. reply_t: time of that reply.
    activity_t: time of the last message of either side. 0 for what is unknown.
    """
    tokens, reply_t, activity_t = 0, 0.0, 0.0
    if not transcript_path:
        return tokens, reply_t, activity_t
    try:
        with open(transcript_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - TAIL_BYTES))
            lines = f.read().split(b"\n")
    except OSError:
        return tokens, reply_t, activity_t
    for line in reversed(lines):
        if not any(mark in line for mark in (b'"assistant"', b'"user"', b'"compact_boundary"')):
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("subtype") == "compact_boundary":
            break
        if entry.get("type") not in ("assistant", "user") or entry.get("isSidechain"):
            continue
        t = _timestamp(entry)
        activity_t = activity_t or t
        if entry["type"] != "assistant":
            continue
        reply_t = reply_t or t
        usage = (entry.get("message") or {}).get("usage") or {}
        tokens = sum(usage.get(k) or 0 for k in (
            "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
        if tokens:
            break
    return tokens, reply_t, activity_t


def _timestamp(entry: dict) -> float:
    try:
        return datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError, AttributeError):
        return 0.0


def chunk_age_minutes(session_id: str, at: float | None = None) -> float:
    """Age of this session's last rlm_chunk() at a given time (default: now), inf
    when it has none. Pass the time of the last reply to measure the work done since
    the chunk, not the time that went by: a session saved just before the user left
    is still saved an hour later."""
    last = max((e.get("t", 0) for e in session_chunks(session_id)), default=0)
    return max(0.0, ((at or time.time()) - last) / 60.0) if last else float("inf")


def allowed_growth(first_tokens: int) -> int:
    limit = 200_000 if first_tokens < 200_000 else 1_000_000
    return max(0, min(MAX_GROWTH, (limit - first_tokens) // 2))


def must_let_through(pending: dict, tokens: int) -> bool:
    """The safety valve: a session is never held back until it hits the wall."""
    first = pending.get("first_tokens") or 0
    attempts = pending.get("attempts", 0)
    if not first or not tokens:
        return attempts >= MAX_ATTEMPTS_BLIND
    return attempts >= MAX_ATTEMPTS or tokens - first >= allowed_growth(first)


def pending_dir() -> Path:
    return rlm_home() / "compact_pending"


def _pending_path(session_id: str) -> Path | None:
    path = trace_path(session_id)      # same check on the id
    return pending_dir() / f"{path.stem}.json" if path else None


def load_pending(session_id: str) -> dict | None:
    path = _pending_path(session_id)
    try:
        data = json.loads(path.read_text()) if path else None
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def save_pending(session_id: str, data: dict) -> None:
    path = _pending_path(session_id)
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data))
    os.replace(tmp, path)


def clear_pending(session_id: str) -> None:
    path = _pending_path(session_id)
    if path is None:
        return
    path.unlink(missing_ok=True)
    try:
        path.parent.rmdir()            # empty again: the nudge hooks go back to sleep
    except OSError:
        pass
