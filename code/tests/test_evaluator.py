"""The evaluator must catch broken plans, not just pass good ones."""
import csv
import importlib.util
import json

import pytest
from conftest import CODE_DIR, DATASET_DIR

from orchestrate.data import read_requests

spec = importlib.util.spec_from_file_location("evaluator", CODE_DIR / "evaluation" / "main.py")
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)

REQUEST = {r["case_id"]: r for r in read_requests(DATASET_DIR / "sample_marketing_requests.csv")}["case_01"]
GOOD = {r["case_id"]: r for r in csv.DictReader(open(DATASET_DIR / "sample_output.csv", encoding="utf-8"))}["case_01"]


def _row(**changes):
    row = dict(GOOD)
    for col, value in changes.items():
        row[col] = json.dumps(value) if col.endswith("_json") else value
    return row


def test_worked_plan_passes(ds):
    assert evaluator.check_case(ds, REQUEST, dict(GOOD), [])["verdict"] in ("PASS", "WARN")


@pytest.mark.parametrize("changes, area, needle", [
    ({"allocations_json": [{"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_110"}, "allocation_usd": 55},
                           {"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_29"}, "allocation_usd": 110}]},
     "decision", "fails <= 10.0%"),                                    # Boston video breaks the uninstall limit
    ({"allocations_json": [{"ad_variant_id": "ad_12", "scope": {"scope_id": "scope_29"}, "allocation_usd": 50}],
      "unallocated_budget_usd": "130"}, "decision", "settled"),       # Seattle text still pending at cutoff
    ({"allocations_json": [{"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_29"}, "allocation_usd": 165}],
      "unallocated_budget_usd": "15"}, "decision", "scope cap"),
    ({"unallocated_budget_usd": "40"}, "decision", "!= budget"),
    ({"evidence_refs_json": [{"source_id": "case_01", "detail": "x"}, {"source_id": "scope_110", "detail": "x"},
                             {"source_id": "scope_29", "detail": "x"},
                             {"source_id": "secondary-report_05", "detail": "after cutoff"}]}, "evidence", "after"),
])
def test_broken_plans_fail(ds, changes, area, needle):
    result = evaluator.check_case(ds, REQUEST, _row(**changes), [])
    assert result["verdict"] == "FAIL"
    assert any(needle in issue for issue in result[area]), result


def test_independent_cost_check_catches_wrong_metric(ds):
    metrics = json.loads(GOOD["decision_metrics_json"])
    metrics[0]["primary"]["value"] = 1.23
    result = evaluator.check_case(ds, REQUEST, _row(decision_metrics_json=metrics), [])
    assert result["verdict"] == "FAIL" and any("vs records" in i for i in result["reasoning"])


def test_all_published_worked_plans_pass_hard_checks(ds):
    requests = {r["case_id"]: r for r in read_requests(DATASET_DIR / "sample_marketing_requests.csv")}
    for row in csv.DictReader(open(DATASET_DIR / "sample_output.csv", encoding="utf-8")):
        assert evaluator.check_case(ds, requests[row["case_id"]], row, [])["verdict"] != "FAIL", row["case_id"]


def test_unallocated_claims_are_checked_against_plan(ds):
    ok = evaluator.check_case(ds, REQUEST, _row(rationale=GOOD["rationale"] + " $15 remains unallocated."), [])
    bad = evaluator.check_case(ds, REQUEST, _row(rationale=GOOD["rationale"] + " $40 remains unallocated."), [])
    assert ok["verdict"] != "FAIL"
    assert bad["verdict"] == "FAIL" and any("$40" in i for i in bad["reasoning"])
