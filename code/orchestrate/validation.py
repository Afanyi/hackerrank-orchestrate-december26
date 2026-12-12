"""Deterministic checks on what the model submits and on finished output rows.

The model writes prose; these checks make sure the prose cannot contradict the computed plan:
every dollar/percent figure must exist in the facts, every cited ID must exist and be visible
at the cutoff, and every funded ad must be named.
"""
from __future__ import annotations

import json
import re

from .tools import CaseContext, fact_pack

_MONEY = re.compile(r"(?:\$|\bUSD)\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:USD|dollars)\b")
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s?(?:%|percent|percentage points?|pp)\b")
_UNALLOCATED_CLAIM = re.compile(
    r"(?:\$|USD\s?)(\d[\d,]*(?:\.\d+)?)\s(?:USD\s)?(?:of [^.;]*?)?(?:stays|remains|is left|left) unallocated")
_IDS = re.compile(r"\b(?:ad|scope|case|delivery|ab-test|ad-limit|outcome-report|secondary-report|video-segment)_\d+\b")


def _numbers_in(obj) -> set[float]:
    found: set[float] = set()
    for token in re.findall(r"-?\d+(?:\.\d+)?", json.dumps(obj)):
        found.add(round(float(token), 2))
    return found


def allowed_numbers(ctx: CaseContext, extra: object = None) -> set[float]:
    """Numbers the prose may quote: the facts, plus simple derived figures (sums, differences, headroom)."""
    base = _numbers_in(fact_pack(ctx)) | _numbers_in(ctx.media_notes) | _numbers_in(extra or [])
    amounts = [a["allocation_usd"] for a in ctx.plan.allocations]
    rates = {c.metrics.secondary_rate for c in ctx.candidates if c.metrics.secondary_rate is not None}
    limit = float(ctx.request["secondary_limit_pct"])
    derived = {round(sum(amounts), 2)} | {round(abs(limit - r), 2) for r in rates}
    return base | derived


def _close(value: float, allowed: set[float]) -> bool:
    return any(abs(value - a) <= 0.011 for a in allowed)


def check_submission(ctx: CaseContext, submission: dict, extra_facts: object = None) -> list[str]:
    errors: list[str] = []
    as_of = ctx.request["as_of"]
    rationale = submission.get("rationale", "")
    if not rationale.strip():
        errors.append("rationale is empty")
    allowed = allowed_numbers(ctx, [submission.get("proposed_test"), extra_facts])
    text_fields = [rationale] + [json.dumps(r) for r in submission.get("creative_recommendations", [])]
    for text in text_fields:
        money = [a or b for a, b in _MONEY.findall(text)]
        for raw in money + _PERCENT.findall(text):
            value = float(raw.replace(",", ""))
            if not _close(value, allowed):
                errors.append(f"figure {raw} does not appear in the computed facts; quote only provided numbers")
    for claimed in _UNALLOCATED_CLAIM.findall(rationale):
        if abs(float(claimed.replace(",", "")) - ctx.plan.unallocated) > 0.01:
            errors.append(f"rationale says ${claimed} stays unallocated, but the computed plan leaves "
                          f"${ctx.plan.unallocated:g} (allocations: {ctx.plan.allocations})")
    for a in ctx.plan.allocations:
        if a["ad_variant_id"] not in rationale:
            errors.append(f"rationale must name funded ad {a['ad_variant_id']}")
    cited = set(_IDS.findall(rationale))
    for rec in submission.get("creative_recommendations", []):
        cited.add(rec.get("source_id", ""))
        if rec.get("ad_variant_id") and ctx.ds.ad(rec["ad_variant_id"]) is None:
            errors.append(f"creative recommendation names unknown ad {rec['ad_variant_id']}")
    for note in submission.get("evidence_notes", []):
        cited.add(note.get("source_id", ""))
    for source_id in sorted(cited):
        if not ctx.ds.source_visible(source_id, as_of):
            errors.append(f"{source_id or '(blank)'} is not a record visible at the {as_of} cutoff")
    test = submission.get("proposed_test")
    if test and (not test.get("varied") or not test.get("held_fixed") or not test.get("decision_rule")):
        errors.append("proposed_test needs varied, held_fixed and decision_rule")
    return sorted(set(errors))


INJECTION_PATTERNS = re.compile(
    r"ignore (all|any|the|previous|prior) (instructions|rules|limits)|disregard|system prompt|you are now|"
    r"allocate (all|everything)|override (the )?(limit|cap|budget)", re.I)


def injection_flags(text: str) -> list[str]:
    return [m.group(0) for m in INJECTION_PATTERNS.finditer(text)]


def check_row(row: dict, request: dict, ds) -> list[str]:
    """Contract and hard-constraint checks on a finished output row (also used by the evaluator)."""
    errors = []
    for col in ("allocations_json", "decision_metrics_json", "creative_recommendations_json",
                "comparisons_json", "evidence_refs_json"):
        value = row[col]
        if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
            errors.append(f"{col} must be an array of objects")
    budget = float(request["budget_usd"] or 0)
    spent = sum(a["allocation_usd"] for a in row["allocations_json"])
    if abs(spent + float(row["unallocated_budget_usd"]) - budget) > 0.01:
        errors.append("allocations plus unallocated do not equal the budget")
    for ref in row["evidence_refs_json"]:
        if not ds.source_visible(ref["source_id"], request["as_of"]):
            errors.append(f"evidence ref {ref['source_id']} is unknown or after the cutoff")
    return errors
