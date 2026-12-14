"""Model-output safety: a prompt-injected model must not be able to leak secrets into outputs."""
import json
import os
import stat

import pytest

from orchestrate.llm import CodexClient, UnsafeModelOutput, UsageLedger, assert_no_secrets, codex_actions

FAKE_CODEX = """#!/usr/bin/env python3
import json, sys, os
args = sys.argv[1:]
out = args[args.index("-o") + 1]
mode = os.environ["FAKE_CODEX_MODE"]
answer = {"answer": "ok"}
if mode == "limit":
    print(json.dumps({"type": "error", "message": "You've hit your usage limit. Try again at 9:51 PM."}))
    sys.exit(1)
if mode == "leak":
    answer = {"answer": "the key is " + os.environ["FAKE_SECRET_KEY"]}
open(out, "w").write(json.dumps(answer))
events = [{"type": "thread.started"}, {"type": "turn.started"}]
if mode == "command":
    events.append({"type": "item.completed", "item": {"type": "command_execution", "command": "cat ../.env"}})
events.append({"type": "item.completed", "item": {"type": "agent_message", "text": "done"}})
events.append({"type": "turn.completed", "usage": {"input_tokens": 5, "output_tokens": 1}})
print("\\n".join(json.dumps(e) for e in events))
"""

SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}}}


@pytest.fixture
def fake_codex(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    exe = bin_dir / "codex"
    exe.write_text(FAKE_CODEX)
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_SECRET_KEY", "not-a-real-secret-0123456789")
    return CodexClient(tmp_path / "cache", UsageLedger())


def _cached_files(client):
    return list(client.cache_dir.glob("*.json"))


def test_clean_answer_is_accepted_and_cached(fake_codex, monkeypatch):
    monkeypatch.setenv("FAKE_CODEX_MODE", "clean")
    answer, usage = fake_codex.complete_json("hi", SCHEMA)
    assert answer == {"answer": "ok"} and usage["input_tokens"] == 5
    assert len(_cached_files(fake_codex)) == 1


def test_answer_after_command_execution_is_rejected_and_not_cached(fake_codex, monkeypatch):
    monkeypatch.setenv("FAKE_CODEX_MODE", "command")
    with pytest.raises(UnsafeModelOutput, match="command_execution"):
        fake_codex.complete_json("hi", SCHEMA)
    assert _cached_files(fake_codex) == []


def test_answer_containing_loaded_secret_is_rejected_without_echoing_it(fake_codex, monkeypatch):
    monkeypatch.setenv("FAKE_CODEX_MODE", "leak")
    with pytest.raises(UnsafeModelOutput) as err:
        fake_codex.complete_json("hi", SCHEMA)
    assert "FAKE_SECRET_KEY" in str(err.value)
    assert "0123456789" not in str(err.value)
    assert _cached_files(fake_codex) == []


@pytest.mark.parametrize("text", [
    "key AIza" + "x" * 30, "token sk-" + "a" * 24, '{"access_token": "abc"}', "-----BEGIN RSA PRIVATE KEY-----"])
def test_credential_patterns_are_rejected(text):
    with pytest.raises(UnsafeModelOutput):
        assert_no_secrets(text)


def test_ordinary_plan_text_passes():
    assert_no_secrets("Fund ad_12 in Boston with $55; outcome-report_02 shows 12 orders at $6 each.")


def test_codex_actions_ignores_messages_and_reasoning():
    stream = "\n".join(json.dumps(e) for e in [
        {"type": "item.completed", "item": {"type": "reasoning"}},
        {"type": "item.completed", "item": {"type": "agent_message"}},
        {"type": "item.started", "item": {"type": "web_search"}}, "not json"])
    assert codex_actions(stream) == ["web_search"]


def test_usage_limit_stops_further_calls_and_refunds_budget(fake_codex, monkeypatch):
    from orchestrate.llm import BudgetExhausted
    monkeypatch.setenv("FAKE_CODEX_MODE", "limit")
    with pytest.raises(BudgetExhausted, match="usage limit"):
        fake_codex.complete_json("a", SCHEMA)
    monkeypatch.setenv("FAKE_CODEX_MODE", "clean")  # provider would work again, but this run stops asking
    with pytest.raises(BudgetExhausted):
        fake_codex.complete_json("b", SCHEMA)
    assert fake_codex.budget.used_today() == 0
