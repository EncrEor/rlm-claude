"""
Compact guard hooks: pre_compact_chunk.py and compact_nudge.py.

ABOUTME: Runs the real hook scripts against a throwaway HOME: who is held back, what
ABOUTME: Claude is asked, when the safety valve opens, what the summary is told to keep.
"""

import json
import time
from datetime import datetime, timezone

from tests.test_session_trace import base_payload, edits, events, run_hook, write_trace


def stamp(minutes_ago):
    return datetime.fromtimestamp(time.time() - minutes_ago * 60, timezone.utc).isoformat().replace("+00:00", "Z")


def transcript(home, tokens, idle=0, name="t.jsonl"):
    path = home / name
    path.write_text(json.dumps({"type": "assistant", "timestamp": stamp(idle), "message": {"usage": {
        "input_tokens": 1, "cache_read_input_tokens": tokens - 1}}}) + "\n")
    return str(path)


def compact(home, session="s1", trigger="auto", tokens=567_000, idle=0, **extra):
    return run_hook("pre_compact_chunk.py", {
        "session_id": session, "transcript_path": transcript(home, tokens, idle), "cwd": "/work/proj",
        "hook_event_name": "PreCompact", "trigger": trigger, **extra}, home)


def nudge(home, session="s1", event="PostToolBatch", **extra):
    out = run_hook("compact_nudge.py", {"session_id": session, "hook_event_name": event, **extra}, home).stdout
    return json.loads(out)["hookSpecificOutput"] if out else None


def chunk(home, session="s1", chunk_id="2026-12-25_P_001", **extra):
    run_hook("reset_chunk_counter.py", {**base_payload(session_id=session),
             "tool_response": f"✓ Chunk {chunk_id} created", **extra}, home)


def wake(home, session="s1", **extra):
    return run_hook("compact_wake.py", {"session_id": session, "trigger": "auto", **extra}, home)


def old_chunk(home, minutes_ago, session="s1"):
    write_trace(home, session, [{"type": "chunk", "t": time.time() - minutes_ago * 60, "chunk_id": "c1"}])


def config(home, **values):
    path = home / ".claude" / "rlm" / "session_trace.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(values))


def pending(home):
    return home / ".claude" / "rlm" / "compact_pending"


class TestFreshness:
    def test_manual_blocked_without_chunk_then_passes(self, tmp_path):
        assert compact(tmp_path, trigger="manual").returncode == 2
        assert not pending(tmp_path).exists()
        chunk(tmp_path)
        assert compact(tmp_path, trigger="manual").returncode == 0

    def test_chunk_of_another_session_does_not_unlock(self, tmp_path):
        chunk(tmp_path, session="other")
        assert compact(tmp_path, trigger="manual").returncode == 2
        assert compact(tmp_path).returncode == 2
        assert compact(tmp_path, session="other").returncode == 0

    def test_old_chunk_and_subagent_chunk_do_not_count(self, tmp_path):
        write_trace(tmp_path, "s1", [{"type": "chunk", "t": time.time() - 16 * 60, "chunk_id": "old"}])
        chunk(tmp_path, agent_id="a1")
        assert compact(tmp_path).returncode == 2


class TestAuto:
    def test_held_then_asked_then_released(self, tmp_path):
        assert compact(tmp_path).returncode == 2
        asked = nudge(tmp_path)
        assert asked["hookEventName"] == "PostToolBatch" and "rlm_chunk()" in asked["additionalContext"]
        assert nudge(tmp_path) is None                       # not at every tool call
        chunk(tmp_path)
        assert nudge(tmp_path, event="Stop") is None
        result = compact(tmp_path)
        assert result.returncode == 0 and "2026-12-25_P_001" in result.stdout and "verbatim" in result.stdout
        assert not pending(tmp_path).exists()
        assert [e["outcome"] for e in events(tmp_path, "s1") if e["type"] == "compact"] == ["held", "saved"]

    def test_stop_asks_once_and_never_loops(self, tmp_path):
        compact(tmp_path)
        nudge(tmp_path)
        assert nudge(tmp_path, event="Stop", stop_hook_active=True) is None
        assert nudge(tmp_path, event="Stop")
        assert nudge(tmp_path, event="Stop") is None

    def test_valve_opens_on_growth(self, tmp_path):
        assert compact(tmp_path, tokens=567_000).returncode == 2
        assert compact(tmp_path, tokens=640_000).returncode == 2
        assert compact(tmp_path, tokens=650_000).returncode == 0
        assert not pending(tmp_path).exists()

    def test_valve_opens_before_the_limit_of_small_and_full_windows(self, tmp_path):
        for session, first, later in (("small", 167_000, 184_000), ("full", 967_000, 984_000)):
            assert compact(tmp_path, session=session, tokens=first).returncode == 2
            assert compact(tmp_path, session=session, tokens=later).returncode == 0

    def test_valve_opens_when_size_is_unknown(self, tmp_path):
        payload = {"session_id": "s1", "trigger": "auto", "transcript_path": "/nowhere"}
        codes = [run_hook("pre_compact_chunk.py", payload, tmp_path).returncode for _ in range(16)]
        assert codes == [2] * 15 + [0]

    def test_subagent_is_never_held_nor_asked(self, tmp_path):
        assert compact(tmp_path, agent_id="a1").returncode == 0
        compact(tmp_path)
        assert nudge(tmp_path, agent_id="a1") is None

    def test_config_checklist_and_opt_out(self, tmp_path):
        config(tmp_path, compact_checklist="skill my-list")
        compact(tmp_path)
        assert "skill my-list" in nudge(tmp_path)["additionalContext"]
        config(tmp_path, block_auto_compact=False)
        assert compact(tmp_path, session="s2").returncode == 0

    def test_broken_input_never_traps_a_session(self, tmp_path):
        assert run_hook("pre_compact_chunk.py", None, tmp_path, stdin_raw="not json").returncode == 0
        assert run_hook("compact_nudge.py", None, tmp_path, stdin_raw="not json").returncode == 0

    def test_held_session_is_still_reported_as_unsaved(self, tmp_path):
        old = time.time() - 5 * 3600
        write_trace(tmp_path, "s9", [*edits(9, old), {"type": "compact", "t": old, "outcome": "unsaved"}])
        out = run_hook("session_orphans.py", {"session_id": "now", "cwd": "/work/proj"}, tmp_path).stdout
        assert "s9" in out


class TestIdle:
    def test_idle_session_is_held_and_woken(self, tmp_path):
        assert compact(tmp_path, tokens=210_000, idle=55).returncode == 2
        woken = wake(tmp_path)
        assert woken.returncode == 2 and "rlm_chunk()" in woken.stderr
        chunk(tmp_path)
        assert not pending(tmp_path).exists()

    def test_chunk_written_just_before_leaving_still_counts(self, tmp_path):
        old_chunk(tmp_path, 57)
        assert compact(tmp_path, idle=55).returncode == 0

    def test_chunk_followed_by_real_work_does_not_count(self, tmp_path):
        old_chunk(tmp_path, 95)
        assert compact(tmp_path, idle=55).returncode == 2

    def test_woken_twice_then_let_through(self, tmp_path):
        assert [compact(tmp_path, idle=55).returncode for _ in range(3)] == [2, 2, 0]

    def test_user_back_by_himself_is_not_asked(self, tmp_path):
        compact(tmp_path, tokens=210_000, idle=55)
        assert nudge(tmp_path, event="UserPromptSubmit") is None
        assert compact(tmp_path, tokens=567_000).returncode == 2      # a real one starts afresh
        assert compact(tmp_path, tokens=600_000).returncode == 2
        assert nudge(tmp_path)

    def test_no_wake_during_a_turn(self, tmp_path):
        compact(tmp_path)
        assert wake(tmp_path).returncode == 0
        assert wake(tmp_path, agent_id="a1").returncode == 0
