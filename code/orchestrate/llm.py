"""Model clients: the only module that talks to a model.

- CodexClient (default): `codex exec` on the user's ChatGPT subscription, one structured-JSON
  call per request.
- GeminiClient: Gemini API with native tool calling.

Both add a disk cache (reruns are free and reproducible), a persisted daily call budget (a run
stops before a quota instead of failing on it), and per-model token accounting.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from datetime import date
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_MODEL = "gemini-3.5-flash"


@dataclass
class ModelTurn:
    text: str
    calls: list[dict]          # [{"name": str, "args": dict}]
    raw: dict | None = None    # SDK content, replayed verbatim (keeps thought signatures)


@dataclass
class Usage:
    calls: int = 0
    cached_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class UsageLedger:
    by_model: dict[str, Usage] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def record(self, model: str, input_tokens: int, output_tokens: int, cached: bool) -> None:
        with self._lock:
            self._record(model, input_tokens, output_tokens, cached)

    def _record(self, model: str, input_tokens: int, output_tokens: int, cached: bool) -> None:
        u = self.by_model.setdefault(model, Usage())
        u.calls += 1
        u.cached_calls += int(cached)
        u.input_tokens += input_tokens
        u.output_tokens += output_tokens


class UnsafeModelOutput(RuntimeError):
    """The model ran a command/tool it was told not to, or its answer contains a secret."""


_SECRET_PATTERNS = re.compile(
    r"AIza[0-9A-Za-z_\-]{20,}|sk-[A-Za-z0-9_\-]{20,}|gsk_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|"
    r"eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\"(access|refresh|id)_token\"")
_SECRET_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.I)


def assert_no_secrets(text: str) -> None:
    """Reject model output that contains credential-shaped strings or any loaded secret value.
    The error names only what matched, never the secret itself."""
    if m := _SECRET_PATTERNS.search(text):
        raise UnsafeModelOutput(f"model output contains a credential-like string ({m.group(0)[:4]}…)")
    for name, value in os.environ.items():
        if _SECRET_ENV.search(name) and len(value) >= 8 and value in text:
            raise UnsafeModelOutput(f"model output contains the value of ${name}")


# Codex exec JSON items that are just the model talking; anything else means it acted.
_PASSIVE_ITEMS = {"agent_message", "reasoning"}


def codex_actions(jsonl: str) -> list[str]:
    """Item types in a `codex exec --json` stream other than messages/reasoning (commands, file
    changes, MCP/tool calls, web searches)."""
    actions = []
    for line in jsonl.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        item = event.get("item") or {}
        if event.get("type", "").startswith("item.") and item.get("type") not in _PASSIVE_ITEMS:
            actions.append(item.get("type", "unknown"))
    return actions


def codex_error(jsonl: str) -> str:
    """The error message from a `codex exec --json` stream, if any."""
    for line in reversed(jsonl.splitlines()):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict) and event.get("type") in ("error", "turn.failed"):
            return event.get("message") or (event.get("error") or {}).get("message", "")
    return ""


class BudgetExhausted(RuntimeError):
    """Raised instead of making a call that would exceed the configured daily budget, or after the
    provider reported its usage limit (later cases then fall back without further calls)."""


class CallBudget:
    """Counts uncached model calls per provider per day, persisted so separate runs share it."""

    def __init__(self, path: Path, provider: str, max_calls_per_day: int | None):
        self.path, self.provider, self.limit = path, provider, max_calls_per_day
        self._lock = threading.Lock()

    def _load(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def used_today(self) -> int:
        return self._load().get(f"{self.provider}:{date.today()}", 0)

    def acquire(self) -> None:
        with self._lock:
            counts = self._load()
            key = f"{self.provider}:{date.today()}"
            if self.limit is not None and counts.get(key, 0) >= self.limit:
                raise BudgetExhausted(f"{self.provider} daily budget of {self.limit} calls is used up")
            counts[key] = counts.get(key, 0) + 1
            self.path.write_text(json.dumps(counts, indent=1), encoding="utf-8")

    def release(self) -> None:
        """Give back a slot when the call failed and produced nothing."""
        with self._lock:
            counts = self._load()
            key = f"{self.provider}:{date.today()}"
            counts[key] = max(0, counts.get(key, 0) - 1)
            self.path.write_text(json.dumps(counts, indent=1), encoding="utf-8")


class _CachedClient:
    provider = "base"

    def __init__(self, cache_dir: Path, ledger: UsageLedger, model: str, max_calls_per_day: int | None):
        self.model, self.cache_dir, self.ledger = model, cache_dir, ledger
        cache_dir.mkdir(parents=True, exist_ok=True)
        self.budget = CallBudget(cache_dir.parent / "call_budget.json", self.provider, max_calls_per_day)

    def _cached(self, key_payload: dict, produce) -> dict:
        key = hashlib.sha256(json.dumps(key_payload, sort_keys=True, default=str).encode()).hexdigest()
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            entry = json.loads(path.read_text(encoding="utf-8"))
            self.ledger.record(self.model, entry["input_tokens"], entry["output_tokens"], cached=True)
            return entry
        if getattr(self, "limit_reached", None):
            raise BudgetExhausted(self.limit_reached)
        self.budget.acquire()
        try:
            entry = produce()
        except Exception:
            self.budget.release()
            raise
        path.write_text(json.dumps(entry), encoding="utf-8")
        self.ledger.record(self.model, entry["input_tokens"], entry["output_tokens"], cached=False)
        return entry


class CodexClient(_CachedClient):
    """Runs `codex exec` headless: isolated empty working dir, read-only sandbox, no user config,
    final answer constrained by a JSON schema."""
    provider = "codex"

    def __init__(self, cache_dir: Path, ledger: UsageLedger, max_calls_per_day: int | None = None):
        super().__init__(cache_dir, ledger, os.environ.get("CODEX_MODEL", "gpt-6.1-sol"), max_calls_per_day)
        self.reasoning = os.environ.get("CODEX_REASONING_EFFORT", "medium")
        self.timeout_s = int(os.environ.get("CODEX_TIMEOUT_S", 300))

    def complete_json(self, prompt: str, schema: dict, images: list[Path] = ()) -> tuple[dict, dict]:
        """Returns (parsed answer, usage)."""
        image_digests = [hashlib.sha256(p.read_bytes()).hexdigest() for p in images]

        def produce() -> dict:
            with tempfile.TemporaryDirectory(prefix="codex-case-") as work:
                schema_path, answer_path = Path(work) / "schema.json", Path(work) / "answer.json"
                schema_path.write_text(json.dumps(schema), encoding="utf-8")
                cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "--ignore-user-config",
                       "--ignore-rules", "-s", "read-only", "-C", work, "-m", self.model,
                       "-c", 'approval_policy="never"', "-c", f'model_reasoning_effort="{self.reasoning}"',
                       "--json", "--output-schema", str(schema_path), "-o", str(answer_path)]
                for img in images:
                    cmd += ["-i", str(img)]
                done = subprocess.run(cmd + ["-"], input=prompt, capture_output=True, text=True,
                                      timeout=self.timeout_s, cwd=work)
                if done.returncode != 0 or not answer_path.exists():
                    message = codex_error(done.stdout) or done.stderr.strip()[-400:]
                    if "usage limit" in message.lower():
                        self.limit_reached = f"codex usage limit reached: {message[:200]}"
                        raise BudgetExhausted(self.limit_reached)
                    raise RuntimeError(f"codex exec failed ({done.returncode}): {message[:400]}")
                if actions := codex_actions(done.stdout):
                    raise UnsafeModelOutput(f"codex performed actions it was told not to: {sorted(set(actions))}")
                answer_text = answer_path.read_text(encoding="utf-8")
                assert_no_secrets(answer_text)
                usage = {}
                for line in done.stdout.splitlines():
                    if '"turn.completed"' in line:
                        usage = json.loads(line).get("usage", {})
                return {"answer": json.loads(answer_text),
                        "input_tokens": usage.get("input_tokens", 0),
                        "cached_input_tokens": usage.get("cached_input_tokens", 0),
                        "output_tokens": usage.get("output_tokens", 0) + usage.get("reasoning_output_tokens", 0)}

        entry = self._cached({"provider": "codex", "model": self.model, "reasoning": self.reasoning,
                              "prompt": prompt, "schema": schema, "images": image_digests}, produce)
        return entry["answer"], entry


class GeminiClient(_CachedClient):
    provider = "gemini"

    def __init__(self, cache_dir: Path, ledger: UsageLedger, model: str | None = None,
                 min_interval_s: float | None = None, max_retries: int = 6, max_calls_per_day: int | None = None):
        super().__init__(cache_dir, ledger, model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL), max_calls_per_day)
        self.min_interval_s = float(os.environ.get("GEMINI_MIN_INTERVAL_S", 4.0) if min_interval_s is None else min_interval_s)
        self.max_retries = max_retries
        self.thinking_level = os.environ.get("GEMINI_THINKING_LEVEL", "low")
        self._client = None
        self._last_call = 0.0
        self._throttle = threading.Lock()  # one shared request pace across worker threads

    # --- SDK plumbing -------------------------------------------------------------------
    def _sdk(self):
        if self._client is None:
            from google import genai
            api_key = os.environ.get("GEMINI_API_KEY")
            if not api_key:
                raise RuntimeError("GEMINI_API_KEY is not set (see .env.example)")
            self._client = genai.Client(api_key=api_key)
        return self._client

    def _call(self, contents, config):
        from google.genai import errors
        for attempt in range(self.max_retries):
            with self._throttle:
                wait = self.min_interval_s - (time.monotonic() - self._last_call)
                if wait > 0:
                    time.sleep(wait)
                self._last_call = time.monotonic()
            try:
                return self._sdk().models.generate_content(model=self.model, contents=contents, config=config)
            except errors.APIError as e:
                if e.code not in (429, 500, 502, 503, 504) or attempt == self.max_retries - 1:
                    raise
                time.sleep(min(60, 5 * 2 ** attempt))
        raise RuntimeError("unreachable")

    @staticmethod
    def _entry(response) -> dict:
        usage = response.usage_metadata
        content = response.candidates[0].content if response.candidates else None
        if content:
            assert_no_secrets(content.model_dump_json())
        return {
            "content": content.model_dump(mode="json", exclude_none=True) if content else None,
            "input_tokens": (usage.prompt_token_count or 0) if usage else 0,
            "output_tokens": ((usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)) if usage else 0,
        }

    # --- public API ---------------------------------------------------------------------
    def chat(self, system: str, history: list[dict], tools: list[dict]) -> ModelTurn:
        """One agent step. `history` holds {"role": "user", "text"} / {"role": "model", ...ModelTurn}
        / {"role": "tool", "results": [{"name", "response"}]} turns."""
        from google.genai import types

        def produce() -> dict:
            config = types.GenerateContentConfig(
                system_instruction=system, temperature=0, seed=7,
                thinking_config=types.ThinkingConfig(thinking_level=self.thinking_level),
                tools=[types.Tool(function_declarations=[types.FunctionDeclaration(**t) for t in tools])],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            )
            return self._entry(self._call(_to_contents(history), config))

        entry = self._cached({"model": self.model, "thinking": self.thinking_level, "system": system,
                              "history": history, "tools": tools}, produce)
        content = entry["content"] or {"parts": []}
        parts = content.get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        calls = [{"name": p["function_call"]["name"], "args": p["function_call"].get("args") or {}}
                 for p in parts if p.get("function_call")]
        return ModelTurn(text=text, calls=calls, raw=content)

    def describe_media(self, data: bytes, mime_type: str, question: str) -> str:
        from google.genai import types

        def produce() -> dict:
            config = types.GenerateContentConfig(temperature=0, seed=7)
            contents = [types.Content(role="user", parts=[types.Part.from_bytes(data=data, mime_type=mime_type),
                                                          types.Part.from_text(text=question)])]
            return self._entry(self._call(contents, config))

        digest = hashlib.sha256(data).hexdigest()
        entry = self._cached({"model": self.model, "media": digest, "question": question}, produce)
        parts = (entry["content"] or {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def _to_contents(history: list[dict]):
    from google.genai import types
    contents = []
    for turn in history:
        if turn["role"] == "user":
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=turn["text"])]))
        elif turn["role"] == "model":
            contents.append(types.Content.model_validate(turn["raw"]))
        else:
            contents.append(types.Content(role="user", parts=[
                types.Part.from_function_response(name=r["name"], response=r["response"]) for r in turn["results"]]))
    return contents
