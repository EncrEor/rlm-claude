#!/usr/bin/env python3
"""
RLM Hook PostToolUse - after rlm_chunk.

ABOUTME: Ties a chunk to its session: trace line + session_id/transcript_path in index.json.

Matcher: mcp__rlm-server__rlm_chunk

1. The session trace gets a "chunk" event. pre_compact_chunk.py reads its time to
   decide whether THIS session may compact, and session_orphans.py knows the
   session was saved: do not remove this step.
2. index.json gets session_id + transcript_path on that chunk: a summary can
   be traced back to the raw transcript while Claude Code still keeps it.
"""
import json
import re
import sys
from pathlib import Path

# Server replies: "✓ Chunk <id> created ..." or "Existing chunk: <id>" (duplicate).
_CHUNK_ID = re.compile(r"(?:Chunk|Existing chunk:)\s+([A-Za-z0-9_&#.\-]+)")


def chunk_id_from(payload: dict) -> str | None:
    response = payload.get("tool_response")
    text = response if isinstance(response, str) else json.dumps(response, ensure_ascii=False)
    match = _CHUNK_ID.search(text or "")
    return match.group(1) if match else None


def tie_chunk_to_session():
    sys.path.insert(0, str(Path(__file__).parent))
    from compact_guard import clear_pending
    from session_common import append_event, link_chunk_to_session, read_payload

    payload = read_payload()
    chunk_id = chunk_id_from(payload)
    if not chunk_id:
        return
    event = {"type": "chunk", "chunk_id": chunk_id}
    if payload.get("agent_id"):
        event["agent_id"] = payload["agent_id"]     # a subagent's chunk does not save the main session
    append_event(payload, event)
    if not payload.get("agent_id"):
        clear_pending(payload.get("session_id", ""))       # saved: stop asking for it
    session_id = payload.get("session_id")
    if session_id:
        link_chunk_to_session(chunk_id, session_id, payload.get("transcript_path"))


def main():
    try:
        tie_chunk_to_session()
    except Exception:
        pass


if __name__ == "__main__":
    main()
