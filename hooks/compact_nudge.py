#!/usr/bin/env python3
"""
RLM Hook PostToolBatch / UserPromptSubmit / Stop - ask for the save an automatic
compaction is waiting for.

ABOUTME: PreCompact can block but cannot talk to Claude. While a compaction is held
ABOUTME: back, this hook tells Claude to save now; it is silent the rest of the time.

Registered behind `[ -d ~/.claude/rlm/compact_pending ]`, so Python only starts
while some session has a compaction waiting. Asks once, then again every
REPEAT_MINUTES, and one last time when the turn ends without the save.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compact_guard as guard
from i18n import t
from session_common import load_config, read_payload

REPEAT_MINUTES = 10


def main() -> None:
    payload = read_payload()
    session_id = payload.get("session_id", "")
    if payload.get("agent_id") or payload.get("stop_hook_active"):
        return
    pending = guard.load_pending(session_id)
    if pending is None or pending.get("idle"):
        return                         # an idle session is woken by compact_wake.py
    now = time.time()
    if payload.get("hook_event_name") == "Stop":
        if pending.get("stop_nudged"):
            return
        pending["stop_nudged"] = True
    elif now - pending.get("nudged_t", 0) < REPEAT_MINUTES * 60:
        return

    text = t("compact_nudge").format(age=pending.get("age", "?"))
    checklist = load_config()["compact_checklist"]
    if checklist:
        text += "\n" + t("compact_nudge_checklist").format(checklist=checklist)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": payload.get("hook_event_name", "PostToolBatch"),
        "additionalContext": f"[RLM] {text}",
    }}, ensure_ascii=False))
    pending["nudged_t"] = now
    guard.save_pending(session_id, pending)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.stderr.write(f"[RLM] compact_nudge: {exc!r}\n")
    sys.exit(0)
