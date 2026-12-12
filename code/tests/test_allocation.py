import csv
import json

import pytest
from conftest import DATASET_DIR

from orchestrate.allocation import allocate, build_candidates
from orchestrate.data import read_requests
from orchestrate.request_terms import parse_terms

SAMPLES = read_requests(DATASET_DIR / "sample_marketing_requests.csv")
EXPECTED = {r["case_id"]: r for r in csv.DictReader(open(DATASET_DIR / "sample_output.csv", encoding="utf-8"))}
SCORED = read_requests(DATASET_DIR / "marketing_requests.csv")


def _plan(ds, request):
    terms = parse_terms(request["question"], request["as_of"])
    return allocate(build_candidates(ds, request, terms), float(request["budget_usd"] or 0), request["objective"], terms)


def _norm(allocations):
    return sorted((a["ad_variant_id"], a["scope"]["scope_id"], a["allocation_usd"]) for a in allocations)


@pytest.mark.parametrize("request_row", SAMPLES, ids=lambda r: r["case_id"])
def test_sample_allocation_matches_worked_plan(ds, request_row):
    plan = _plan(ds, request_row)
    expected = EXPECTED[request_row["case_id"]]
    assert _norm(plan.allocations) == _norm(json.loads(expected["allocations_json"]))
    assert plan.unallocated == pytest.approx(float(expected["unallocated_budget_usd"]))


@pytest.mark.parametrize("request_row", SCORED, ids=lambda r: r["case_id"])
def test_scored_plan_respects_hard_constraints(ds, request_row):
    plan = _plan(ds, request_row)
    by_pair = {(c.metrics.ad_id, c.metrics.scope_id): c for c in plan.candidates}
    spent = sum(a["allocation_usd"] for a in plan.allocations)
    assert spent + plan.unallocated == pytest.approx(float(request_row["budget_usd"] or 0))
    per_scope: dict[str, float] = {}
    for a in plan.allocations:
        c = by_pair[(a["ad_variant_id"], a["scope"]["scope_id"])]
        assert c.eligible and c.meets_limit is True and c.metrics.outcome_status == "confirmed"
        assert c.ad_cap is None or a["allocation_usd"] <= c.ad_cap
        per_scope[c.scope["scope_id"]] = per_scope.get(c.scope["scope_id"], 0) + a["allocation_usd"]
    for sid, total in per_scope.items():
        cap = next(c.scope["max_spend_usd"] for c in plan.candidates if c.scope["scope_id"] == sid)
        assert cap is None or total <= cap


@pytest.mark.parametrize("request_row", SCORED, ids=lambda r: r["case_id"])
def test_template_rationale_agrees_with_plan(ds, request_row):
    from orchestrate.assemble import template_rationale

    terms = parse_terms(request_row["question"], request_row["as_of"])
    plan = _plan(ds, request_row)
    text = template_rationale(plan, request_row, terms)
    if plan.allocations and plan.unallocated == 0:
        assert "stays unallocated" not in text and "full $" in text
    if plan.unallocated > 0:
        assert "stays unallocated" in text or "No placement is fundable" in text
    assert "0 option" not in text


@pytest.mark.parametrize("request_row", SAMPLES + SCORED, ids=lambda r: r["case_id"])
def test_empty_plan_rationale_names_real_cause(ds, request_row):
    from orchestrate.assemble import template_rationale

    plan = _plan(ds, request_row)
    if plan.allocations:
        return
    text = template_rationale(plan, request_row, parse_terms(request_row["question"], request_row["as_of"]))
    if any(c.fundable for c in plan.candidates):
        assert "No placement is fundable" not in text and "passed the evidence" in text
    else:
        assert "No placement is fundable" in text
