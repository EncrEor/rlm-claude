#!/usr/bin/env python3
"""
RLM Hook PreCompact (auto, asyncRewake) - wake an idle session so it can save.

ABOUTME: Claude Code compacts a session left idle for about an hour. Nobody is there
ABOUTME: to save first, so this hook wakes Claude (exit 2) once the compaction is held.

Runs in the background next to pre_compact_chunk.py, which takes the decision and
writes it in compact_pending/<session_id>.json; this hook only waits for that file.
Silent for every other compaction: there, compact_nudge.py asks during the turn.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compact_guard as guard
from i18n import t
from session_common import load_config, read_payload

WAIT_SECONDS = 8


def main() -> int:
    started = time.time()
    payload = read_payload()
    if payload.get("agent_id") or payload.get("trigger") != "auto":
        return 0
    while time.time() - started < WAIT_SECONDS:
        pending = guard.load_pending(payload.get("session_id", "")) or {}
        if pending.get("idle") and pending.get("held_t", 0) >= started - 2:
            text = t("compact_wake").format(age=pending.get("age", "?"))
            checklist = load_config()["compact_checklist"]
            if checklist:
                text += "\n" + t("compact_nudge_checklist").format(checklist=checklist)
            sys.stderr.write(f"[RLM] {text}\n")
            return 2
        time.sleep(0.25)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        code = 0
    sys.exit(code)
