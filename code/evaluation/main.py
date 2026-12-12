"""Evaluate a generated output.csv case by case and write evaluation.md and usage_report.md.

The checks deliberately re-derive the funded metrics from raw records instead of reusing the
agent's allocation code, so they can catch a bug in the agent rather than repeat it.

    python code/evaluation/main.py            # evaluates ./output.csv with code/evaluation/traces
"""
from __future__ import annotations

import argparse
import csv
import json
import operator
import re
import sys
from collections import Counter
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = CODE_DIR.parent
sys.path.insert(0, str(CODE_DIR))

from orchestrate.data import Dataset, read_requests  # noqa: E402  (data access only)
from orchestrate.writer import HEADER  # noqa: E402

OPS = {"<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}
NON_QUALIFYING = ("Operational dashboard export", "Dashboard placeholder", "Provisional")
MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)")


# --- independent re-derivation ----------------------------------------------------------------

def _latest(rows: list[dict], key: str, value: str, as_of: str) -> dict | None:
    rows = [r for r in rows if r[key] == value and r["reported_on"] <= as_of
            and not (r.get("measurement_definition") or "").startswith(NON_QUALIFYING)]
    return max(rows, key=lambda r: r["reported_on"]) if rows else None


def derive_pair(ds: Dataset, request: dict, ad_id: str, scope_id: str) -> dict:
    as_of = request["as_of"]
    deliveries = [d for d in ds.tables["delivery_report"]
                  if d["ad_id"] == ad_id and d["scope_id"] == scope_id and d["delivery_date"] <= as_of]
    spend, outcomes, num, den, settled = 0.0, 0, 0, 0, True
    for d in deliveries:
        spend += d["spend_usd"]
        o = _latest([r for r in ds.tables["outcome_reports"] if r["delivery_id"] == d["delivery_id"]],
                    "event", request["success_event"], as_of)
        s = _latest([r for r in ds.tables["secondary_reports"] if r["delivery_id"] == d["delivery_id"]],
                    "metric", request["secondary_metric"], as_of)
        if not o or o["count"] is None or not s or s["numerator"] is None:
            settled = False
            continue
        outcomes += o["count"]
        num, den = num + s["numerator"], den + s["denominator"]
    rate = 100 * num / den if den else None
    return {"deliveries": len(deliveries), "spend": spend, "outcomes": outcomes, "settled": settled,
            "rate": rate, "cpo": spend / outcomes if outcomes else None}


# --- checks -----------------------------------------------------------------------------------

def check_case(ds: Dataset, request: dict, row: dict, trace: list[dict]) -> dict:
    """Returns {"verdict", "evidence": [...], "reasoning": [...], "decision": [...], "steps": str}."""
    issues = {"evidence": [], "reasoning": [], "decision": []}
    warnings = []
    as_of, budget = request["as_of"], float(request["budget_usd"] or 0)
    try:
        cells = {c: json.loads(row[c]) for c in HEADER if c.endswith("_json")}
    except (json.JSONDecodeError, KeyError) as e:
        return {"verdict": "FAIL", "evidence": [], "reasoning": [], "decision": [f"unparseable row: {e}"], "steps": ""}
    allocations = cells["allocations_json"]
    scopes = {s["scope_id"]: s for s in ds.scopes_for_case(request["case_id"])}

    # Evidence: every cited record exists, belongs to the evidence visible at the cutoff.
    refs = cells["evidence_refs_json"]
    for ref in refs:
        if not ds.source_visible(ref.get("source_id", ""), as_of):
            issues["evidence"].append(f"{ref.get('source_id')} is unknown or dated after {as_of}")
    cited = {r.get("source_id") for r in refs}
    if request["case_id"] not in cited:
        warnings.append("request record not cited")
    for a in allocations:
        if a["scope"]["scope_id"] not in cited:  # worked plans sometimes omit it too, so not a hard failure
            warnings.append(f"funded scope {a['scope']['scope_id']} not cited")

    # Decision: budget, eligibility, caps, secondary limit, settled evidence, peer ads.
    spent = sum(a["allocation_usd"] for a in allocations)
    if abs(spent + float(row["unallocated_budget_usd"]) - budget) > 0.01:
        issues["decision"].append(f"allocated ${spent} + unallocated ${row['unallocated_budget_usd']} != budget ${budget}")
    if spent > budget + 0.01:
        issues["decision"].append("over budget")
    per_scope: Counter = Counter()
    limit = float(request["secondary_limit_pct"])
    for a in allocations:
        ad_id, sid, amount = a["ad_variant_id"], a["scope"]["scope_id"], a["allocation_usd"]
        scope = scopes.get(sid)
        per_scope[sid] += amount
        if scope is None:
            issues["decision"].append(f"{sid} is not a scope of this case")
            continue
        if not scope["eligible"]:
            issues["decision"].append(f"{sid} is not eligible")
        ad = ds.ad(ad_id)
        if not ad or ad["ad_source"] != "campaign":
            issues["decision"].append(f"{ad_id} is not a client campaign ad")
        pair = derive_pair(ds, request, ad_id, sid)
        if not pair["deliveries"] or not pair["settled"] or not pair["outcomes"]:
            issues["decision"].append(f"{ad_id}/{sid} funded without settled outcome and secondary evidence")
        elif not OPS[request["secondary_operator"]](round(pair["rate"], 2), limit):
            issues["decision"].append(f"{ad_id}/{sid} secondary {pair['rate']:.2f}% fails {request['secondary_operator']} {limit}%")
        limits = [l for l in ds.tables["ad_limits"] if l["ad_id"] == ad_id and l["scope_id"] == sid
                  and l["reported_on"] <= as_of and l["effective_on"] <= as_of]
        if limits:
            latest = max(limits, key=lambda l: (l["reported_on"], l["effective_on"]))
            if latest["max_spend_usd"] is not None and amount > latest["max_spend_usd"] + 0.01:
                issues["decision"].append(f"{ad_id}/{sid} ${amount} exceeds ad limit ${latest['max_spend_usd']}")
    for sid, total in per_scope.items():
        cap = scopes.get(sid, {}).get("max_spend_usd")
        if cap is not None and total > cap + 0.01:
            issues["decision"].append(f"{sid} total ${total} exceeds scope cap ${cap}")

    # Reasoning: metrics match the records; prose quotes funded ads and real amounts; tests are complete.
    for m in cells["decision_metrics_json"]:
        if m["primary"]["name"] == "cost_per_outcome" and m["primary"]["status"] == "confirmed":
            pair = derive_pair(ds, request, m["ad_variant_id"], m["scope"]["scope_id"])
            if pair["cpo"] is not None and m["primary"]["value"] is not None and abs(pair["cpo"] - m["primary"]["value"]) > 0.02:
                issues["reasoning"].append(f"{m['ad_variant_id']}/{m['scope']['scope_id']} cost per outcome "
                                           f"{m['primary']['value']} vs records {pair['cpo']:.2f}")
        sec = m["secondary"]
        if sec["value"] is not None and sec["meets_limit"] is not None:
            if OPS[sec["operator"]](sec["value"], sec["limit"]) != sec["meets_limit"]:
                issues["reasoning"].append(f"{m['ad_variant_id']} meets_limit contradicts its value")
    rationale = row["rationale"]
    for a in allocations:
        if a["ad_variant_id"] not in rationale:
            warnings.append(f"rationale does not name funded {a['ad_variant_id']}")
    actual_left = float(row["unallocated_budget_usd"])
    for claimed in re.findall(r"(?:\$|USD\s?)(\d[\d,]*(?:\.\d+)?)\s(?:USD\s)?(?:of [^.;]*?)?(?:stays|remains|is left|left) unallocated",
                              rationale):
        if abs(float(claimed.replace(",", "")) - actual_left) > 0.01:
            issues["reasoning"].append(f"rationale says ${claimed} stays unallocated; the plan leaves ${actual_left:g}")
    for c in cells["comparisons_json"]:
        if c.get("status") == "proposed":
            if not c.get("varied") or not c.get("held_fixed") or not c.get("decision_rule"):
                issues["reasoning"].append("proposed test lacks varied/held_fixed/decision_rule")
            if "estimated_cost_usd" in c and c.get("fits_budget") != (c["estimated_cost_usd"] <= c["available_for_test_usd"]):
                issues["reasoning"].append("test fits_budget contradicts its cost and available balance")
        elif c.get("status") == "analyzed" and not ds.source_visible(c.get("comparison_id", ""), as_of):
            issues["reasoning"].append(f"analyzed comparison {c.get('comparison_id')} not visible at cutoff")
    for rec in cells["creative_recommendations_json"]:
        if rec.get("source_id") and not ds.source_visible(rec["source_id"], as_of):
            issues["evidence"].append(f"creative recommendation cites {rec['source_id']}")

    # Trace: how the row was produced.
    events = [e["event"] for e in trace]
    done = trace[-1] if trace else {}
    source = done.get("source", "no trace")
    model_steps = events.count("model")
    repairs = sum(1 for e in trace if e["event"] == "validate" and e.get("errors"))
    if source == "fallback":
        warnings.append(f"model output not used ({done.get('reason')})")
    flags = next((e.get("injection_flags") for e in trace if e["event"] == "start"), None)
    if flags:
        warnings.append(f"injection-like text handled: {flags}")
    steps = f"{source}; {model_steps} model call(s), {repairs} repair(s)"
    if done.get("exclusions"):
        steps += f"; withdrew {len(done['exclusions'])} pair(s)"

    failed = any(issues.values())
    verdict = "FAIL" if failed else ("WARN" if warnings else "PASS")
    return {"verdict": verdict, **issues, "warnings": warnings, "steps": steps}


def compare_samples(output_path: Path, expected_path: Path) -> dict:
    got = {r["case_id"]: r for r in csv.DictReader(open(output_path, encoding="utf-8"))}
    exp = {r["case_id"]: r for r in csv.DictReader(open(expected_path, encoding="utf-8"))}
    norm = lambda cell: sorted((a["ad_variant_id"], a["scope"]["scope_id"], a["allocation_usd"]) for a in json.loads(cell))
    key = lambda m: (m["ad_variant_id"], m["scope"]["scope_id"])
    score = Counter()
    for cid, e in exp.items():
        g = got.get(cid)
        if g is None:
            continue
        score["cases"] += 1
        score["allocations"] += norm(g["allocations_json"]) == norm(e["allocations_json"])
        score["unallocated"] += abs(float(g["unallocated_budget_usd"]) - float(e["unallocated_budget_usd"])) < 0.01
        gm = {key(m): m for m in json.loads(g["decision_metrics_json"])}
        for m in json.loads(e["decision_metrics_json"]):
            score["metric_rows"] += 1
            mine = gm.get(key(m))
            if mine and all(mine[s][f] == m[s][f] for s in ("primary", "secondary") for f in ("value", "status")) \
                    and mine["secondary"]["meets_limit"] == m["secondary"]["meets_limit"]:
                score["metric_rows_matched"] += 1
        score["proposed_test_expected"] += any(c["status"] == "proposed" for c in json.loads(e["comparisons_json"]))
        score["proposed_test_given"] += any(c["status"] == "proposed" for c in json.loads(g["comparisons_json"]))
        score["creative_expected"] += bool(json.loads(e["creative_recommendations_json"]))
        score["creative_given"] += bool(json.loads(g["creative_recommendations_json"]))
    return dict(score)


# --- reports ----------------------------------------------------------------------------------

def write_evaluation(path: Path, results: dict[str, dict], requests: list[dict], contract: list[str],
                     samples: dict | None, sample_verdicts: Counter | None = None) -> None:
    counts = Counter(r["verdict"] for r in results.values())
    sources = Counter(r["steps"].split(";")[0] for r in results.values())
    lines = ["# Evaluation", "",
             "Each scored case is checked from evidence to decision by `code/evaluation/main.py`, which re-derives "
             "funded metrics from the raw records (independently of the agent's allocation code) and reads the "
             "agent trace for that case.", "",
             "- **Evidence:** every cited record exists and is dated on or before `as_of`; funded scopes and the request are cited.",
             "- **Reasoning:** reported cost per outcome matches the records; `meets_limit` agrees with the value; "
             "the rationale names funded ads and does not explain leftover money that does not exist; proposed tests "
             "state what varies, what is held fixed and a decision rule, and their budget check is consistent.",
             "- **Decision:** allocations + unallocated = budget; only eligible scopes and client ads; settled "
             "evidence; secondary limit met (re-derived); scope caps and ad limits respected.", "",
             "Verdicts: **PASS** (no issue), **WARN** (valid plan, but a note: model output not used, injection-like "
             "text handled, or an uncited request or funded scope), **FAIL** (a hard check failed). Hard checks were "
             "calibrated so that all 37 published worked plans pass.", "",
             "## Summary", "",
             f"- Cases: {len(results)} ({', '.join(f'{v}: {counts[v]}' for v in ('PASS', 'WARN', 'FAIL'))})",
             f"- How rows were produced: {', '.join(f'{k}: {v}' for k, v in sorted(sources.items()))}",
             f"- Output contract: {'OK' if not contract else '; '.join(contract)}"]
    if samples:
        lines += ["", "## Calibration on the 37 sample requests", "",
                  "The sample requests are not scored and are not in `output.csv`. They were run through the same agent "
                  "(`code/evaluation/samples/`) and compared field by field with the published worked plans in "
                  "`dataset/sample_output.csv`. The hard checks above were also run on the published worked plans "
                  "themselves and calibrated until all 37 pass.", "",
                  f"- Verdicts on the agent's sample plans: {', '.join(f'{k}: {v}' for k, v in sorted((sample_verdicts or {}).items()))}",
                  f"- Allocations exact: {samples['allocations']}/{samples['cases']}",
                  f"- Unallocated budget exact: {samples['unallocated']}/{samples['cases']}",
                  f"- Decision-metric rows matching value, status and limit check: "
                  f"{samples['metric_rows_matched']}/{samples['metric_rows']}",
                  f"- Proposed test given where the worked plan has one: {samples['proposed_test_given']} given / "
                  f"{samples['proposed_test_expected']} expected",
                  f"- Creative recommendation given: {samples['creative_given']} given / {samples['creative_expected']} expected"]
    lines += ["", "## Verdicts", "", "| case_id | verdict | reason | steps |", "|---|---|---|---|"]
    for r in requests:
        res = results[r["case_id"]]
        problems = [f"{k}: {p}" for k in ("evidence", "reasoning", "decision") for p in res[k]] + res.get("warnings", [])
        reason = "; ".join(problems) if problems else "evidence, reasoning and decision checks passed"
        lines.append(f"| {r['case_id']} | {res['verdict']} | {reason.replace('|', '/')} | {res['steps']} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_usage_report(path: Path, usage: dict, sample_usage: dict | None = None) -> None:
    n = usage["requests"]
    rows, tot = [], Counter()
    for model, u in usage["by_model"].items():
        fresh = u["calls"] - u["cached_calls"]
        total = u["input_tokens"] + u["output_tokens"]
        rows.append(f"| {usage['provider']} | {model} | {u['calls']} | {fresh} | {u['cached_calls']} | "
                    f"{u['input_tokens']:,} | {u['output_tokens']:,} | {total:,} |")
        tot.update({"calls": u["calls"], "fresh": fresh, "cached": u["cached_calls"], "in": u["input_tokens"],
                    "out": u["output_tokens"]})
    total_tokens = tot["in"] + tot["out"]
    src = usage.get("row_sources", {})
    dev_note = ""
    if sample_usage:
        su = Counter()
        for u in sample_usage["by_model"].values():
            su.update(u)
        dev_note = (f"\n## Not part of the scored run\n\n- Sample calibration run (37 sample requests, "
                    f"`evaluation/samples/`): {su['calls']} calls ({su['calls'] - su['cached_calls']} live), "
                    f"{su['input_tokens']:,} input / {su['output_tokens']:,} output tokens.\n"
                    "- Development runs before the final run (integration tests and a first full run that hit the "
                    "ChatGPT usage limit) also used the same subscription; they are documented in the development "
                    "log, not counted here.\n")
    text = f"""# Token usage and cost

Full run that produced the submitted `output.csv`: **{n} requests**.

| Provider | Model | Model calls | Live calls | Served from cache | Input tokens | Output tokens | Total tokens |
|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}
| **Total** | | **{tot['calls']}** | **{tot['fresh']}** | **{tot['cached']}** | **{tot['in']:,}** | **{tot['out']:,}** | **{total_tokens:,}** |

- Average per request (over all {n} requests): **{total_tokens / n:,.0f} tokens** ({tot['in'] / n:,.0f} input, {tot['out'] / n:,.0f} output), {tot['calls'] / n:.2f} model calls.
- Average per model-handled request ({src.get('agent', 0) + src.get('fallback', 0)} requests): {total_tokens / max(1, src.get('agent', 0) + src.get('fallback', 0)):,.0f} tokens.
- Rows by source: {', '.join(f'{k}: {v}' for k, v in sorted(src.items()))}. Deterministic rows make no model call.
- Token counts are as reported by the provider per call. Codex input includes about 20.7k tokens per call of the Codex CLI's own fixed instructions; output includes reasoning tokens. Calls served from the response cache are counted with the tokens of the original call that produced them.

## Estimated cost

- **Marginal cost: $0.00 total, $0.00 per request.** The model runs through the Codex CLI (`codex exec`) signed in with a ChatGPT Plus subscription, so calls draw on the subscription's usage allowance and are not billed per token.
- No per-token API price is applied because no API key was used; an API-billed equivalent would depend on OpenAI's published price for `{usage['model']}` at the time of the run.
- Reproducing `output.csv` from the shipped cache (`code/cache/llm`) makes no model calls.
{dev_note}"""
    path.write_text(text, encoding="utf-8")


def contract_problems(output_path: Path, requests: list[dict]) -> list[str]:
    raw = output_path.read_bytes()
    problems = []
    if b"\r\n" in raw:
        problems.append("CRLF line endings")
    rows = list(csv.DictReader(open(output_path, encoding="utf-8")))
    if rows and list(rows[0]) != HEADER:
        problems.append("header differs from the contract")
    ids = [r["case_id"] for r in rows]
    want = {r["case_id"] for r in requests}
    if len(ids) != len(set(ids)):
        problems.append("duplicate case_id")
    if set(ids) != want:
        problems.append(f"case_id coverage: {len(want - set(ids))} missing, {len(set(ids) - want)} extra")
    return problems


def evaluate_all(ds: Dataset, requests: list[dict], output: Path, traces: Path) -> dict[str, dict]:
    rows = {r["case_id"]: r for r in csv.DictReader(open(output, encoding="utf-8"))}
    results = {}
    for req in requests:
        trace_path = traces / f"{req['case_id']}.jsonl"
        trace = [json.loads(l) for l in trace_path.read_text(encoding="utf-8").splitlines()] if trace_path.exists() else []
        if req["case_id"] not in rows:
            results[req["case_id"]] = {"verdict": "FAIL", "evidence": [], "reasoning": [], "warnings": [],
                                       "decision": ["no output row"], "steps": "missing"}
            continue
        results[req["case_id"]] = check_case(ds, req, rows[req["case_id"]], trace)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=REPO_ROOT / "dataset")
    parser.add_argument("--requests", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "output.csv")
    parser.add_argument("--traces", type=Path, default=CODE_DIR / "evaluation" / "traces")
    parser.add_argument("--sample-requests", type=Path, default=None, help="defaults to <dataset>/sample_marketing_requests.csv")
    parser.add_argument("--sample-output", type=Path, default=CODE_DIR / "evaluation" / "samples" / "output_samples.csv")
    parser.add_argument("--sample-traces", type=Path, default=CODE_DIR / "evaluation" / "samples" / "traces")
    parser.add_argument("--expected", type=Path, default=None, help="defaults to <dataset>/sample_output.csv")
    parser.add_argument("--report", type=Path, default=CODE_DIR / "evaluation" / "evaluation.md")
    parser.add_argument("--usage", type=Path, default=CODE_DIR / "evaluation" / "usage.json")
    parser.add_argument("--usage-report", type=Path, default=CODE_DIR / "evaluation" / "usage_report.md")
    args = parser.parse_args()

    ds = Dataset(args.dataset)
    requests = read_requests(args.requests or args.dataset / "marketing_requests.csv")
    results = evaluate_all(ds, requests, args.output, args.traces)
    samples = sample_verdicts = None
    if args.sample_output.exists():
        sample_requests = read_requests(args.sample_requests or args.dataset / "sample_marketing_requests.csv")
        samples = compare_samples(args.sample_output, args.expected or args.dataset / "sample_output.csv")
        sample_verdicts = Counter(r["verdict"] for r in
                                  evaluate_all(ds, sample_requests, args.sample_output, args.sample_traces).values())
    write_evaluation(args.report, results, requests, contract_problems(args.output, requests), samples, sample_verdicts)
    if args.usage.exists():
        sample_usage_path = args.sample_traces.parent / "usage.json"
        sample_usage = json.loads(sample_usage_path.read_text(encoding="utf-8")) if sample_usage_path.exists() else None
        write_usage_report(args.usage_report, json.loads(args.usage.read_text(encoding="utf-8")), sample_usage)
    counts = Counter(r["verdict"] for r in results.values())
    print(f"evaluated {len(results)} cases: {dict(counts)} -> {args.report}")


if __name__ == "__main__":
    main()
