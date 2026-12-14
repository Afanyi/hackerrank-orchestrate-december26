from orchestrate.allocation import _allocate_one_block, build_candidates
from orchestrate.data import read_requests
from orchestrate.metrics import pair_metrics
from orchestrate.request_terms import parse_terms
from conftest import DATASET_DIR

REQUESTS = {r["case_id"]: r for r in read_requests(DATASET_DIR / "marketing_requests.csv")}
SAMPLES = {r["case_id"]: r for r in read_requests(DATASET_DIR / "sample_marketing_requests.csv")}


def test_report_settling_after_cutoff_is_pending(ds):
    # case_01: Seattle ad_12 uninstall report settles 2026-06-08, after the 2026-06-05 cutoff.
    pm = {p.ad_id: p for p in pair_metrics(ds, SAMPLES["case_01"], "scope_29")}["ad_12"]
    assert pm.sec_status == "pending" and pm.secondary_rate is None
    assert pm.pending_secondary_until == "2026-06-08"


def test_dashboard_export_is_not_a_qualifying_count(ds):
    report = next(r for r in ds.tables["outcome_reports"] if r["report_id"] == "outcome-report_5211")
    assert report["measurement_definition"].startswith("Operational dashboard export")
    for case in REQUESTS.values():
        for scope in ds.scopes_for_case(case["case_id"]):
            for pm in pair_metrics(ds, case, scope["scope_id"]):
                assert "outcome-report_5211" not in pm.outcome_report_ids


def test_block_picks_most_projected_outcomes(ds):
    # case_54: $150 ad_41 block projects 11 orders, $71 ad_42 block projects 7.
    request = REQUESTS["case_54"]
    terms = parse_terms(request["question"], request["as_of"])
    candidates = build_candidates(ds, request, terms)
    plan = _allocate_one_block([c for c in candidates if c.fundable], candidates, 160, request["objective"])
    assert plan.allocations == [{"ad_variant_id": "ad_41", "scope": {"scope_id": "scope_336"}, "allocation_usd": 150.0}]


def test_reservation_uses_signed_contribution_net_of_incentive(ds):
    # case_59: ad_101 nets 21 * (9.20 - 0.55) - 135 = 46.65, beating ad_102.
    request = REQUESTS["case_59"]
    terms = parse_terms(request["question"], request["as_of"])
    candidates = build_candidates(ds, request, terms)
    plan = _allocate_one_block([c for c in candidates if c.fundable], candidates, 135, request["objective"])
    assert [a["ad_variant_id"] for a in plan.allocations] == ["ad_101"]
