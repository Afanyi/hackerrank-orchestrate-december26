"""Generate output.csv: one campaign allocation plan per marketing request."""
from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from orchestrate.agent import fallback, run_agent, run_single_call
from orchestrate.assemble import build_row
from orchestrate.data import Dataset, read_requests
from orchestrate.llm import BudgetExhausted
from orchestrate.request_terms import parse_terms
from orchestrate.tools import CaseContext, needs_model
from orchestrate.writer import write_output

CODE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CODE_DIR.parent


def load_env_file(path: Path) -> None:
    """Minimal .env reader (KEY=value lines); existing environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and key and value.strip() and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def plan_request(ds: Dataset, request: dict, client, trace: list[dict], llm_scope: str = "needed",
                 frames_dir: Path = CODE_DIR / "cache" / "frames") -> dict:
    terms = parse_terms(request["question"], request["as_of"])
    describe = getattr(client, "describe_media", None)
    ctx = CaseContext(ds, request, terms, describe_media=describe)
    if client is None or (llm_scope == "needed" and not needs_model(ctx)):
        trace.append({"event": "done", "source": "deterministic", "allocations": ctx.plan.allocations,
                      "reason": "no model configured" if client is None else "routed: evidence engine decides fully"})
        return build_row(ds, ctx.plan, request, terms)
    try:
        if hasattr(client, "chat"):
            return run_agent(ctx, client, trace)
        return run_single_call(ctx, client, trace, frames_dir)
    except BudgetExhausted as e:
        trace.append({"event": "budget", "error": str(e)})
        return fallback(ctx, trace, "daily model-call budget reached; rerun later to resume from cache")
    except Exception as e:  # model/CLI failure: keep the validated deterministic plan
        trace.append({"event": "error", "error": f"{type(e).__name__}: {str(e)[:500]}"})
        return fallback(ctx, trace, "model call failed")


def main() -> None:
    load_env_file(REPO_ROOT / ".env")
    load_env_file(CODE_DIR / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=REPO_ROOT / "dataset")
    parser.add_argument("--requests", type=Path, default=None, help="defaults to <dataset>/marketing_requests.csv")
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "output.csv")
    parser.add_argument("--traces", type=Path, default=CODE_DIR / "evaluation" / "traces")
    parser.add_argument("--cache", type=Path, default=CODE_DIR / "cache" / "llm")
    parser.add_argument("--case", action="append", help="only run these case_ids")
    parser.add_argument("--provider", choices=["codex", "gemini"], default=os.environ.get("LLM_PROVIDER", "codex"))
    parser.add_argument("--llm-scope", choices=["needed", "all"], default="needed",
                        help="send only creative/test/benchmark cases to the model (default) or every case")
    parser.add_argument("--max-calls-per-day", type=int,
                        default=int(os.environ["LLM_MAX_CALLS_PER_DAY"]) if os.environ.get("LLM_MAX_CALLS_PER_DAY") else None,
                        help="hard daily cap on uncached model calls; the run falls back instead of exceeding it")
    parser.add_argument("--workers", type=int, default=int(os.environ.get("LLM_WORKERS", 4)),
                        help="cases planned in parallel")
    parser.add_argument("--no-llm", action="store_true", help="deterministic plans only (no model calls)")
    args = parser.parse_args()

    ds = Dataset(args.dataset)
    requests = read_requests(args.requests or args.dataset / "marketing_requests.csv")
    if args.case:
        requests = [r for r in requests if r["case_id"] in args.case]

    client = ledger = None
    if not args.no_llm:
        from orchestrate.llm import CodexClient, GeminiClient, UsageLedger
        ledger = UsageLedger()
        cls = CodexClient if args.provider == "codex" else GeminiClient
        client = cls(args.cache, ledger, max_calls_per_day=args.max_calls_per_day)

    args.traces.mkdir(parents=True, exist_ok=True)
    ds.tables, ds.source_dates  # load shared read-only data before worker threads start

    def run_one(request: dict) -> dict:
        trace: list[dict] = []
        row = plan_request(ds, request, client, trace, args.llm_scope)
        with open(args.traces / f"{request['case_id']}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(event, default=str) + "\n" for event in trace)
        print(f"{request['case_id']}: {trace[-1].get('source', '?')}", flush=True)
        return row

    workers = 1 if client is None else args.workers
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run_one, requests))  # map keeps the input order

    write_output(rows, args.output)
    if ledger:
        sources = {}
        for t in args.traces.glob("*.jsonl"):
            last = json.loads(t.read_text(encoding="utf-8").splitlines()[-1])
            sources[last.get("source", "?")] = sources.get(last.get("source", "?"), 0) + 1
        usage = {"provider": client.provider, "model": client.model, "requests": len(requests), "row_sources": sources,
                 "calls_used_today": client.budget.used_today(),
                 "by_model": {m: asdict(u) for m, u in ledger.by_model.items()}}
        (args.traces.parent / "usage.json").write_text(json.dumps(usage, indent=2), encoding="utf-8")
    print(f"wrote {len(rows)} plans to {args.output}")


if __name__ == "__main__":
    main()
