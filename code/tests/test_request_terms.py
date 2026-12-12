from orchestrate.request_terms import parse_terms


def test_unit_values():
    t = parse_terms("The signed contribution terms published and effective on 2026-12-15 are $22 per qualifying unit "
                    "for ad_09 and $25 for ad_11.", "2026-12-16")
    assert t.unit_values == {"ad_09": 22.0, "ad_11": 25.0}


def test_shared_cap_uses_latest_effective_by_cutoff():
    q = ("The shared cap covers ad_135 and ad_136 together. The shared cap published and effective on 2026-09-29 "
         "was $133. The shared cap published and effective on 2026-10-05 is $110.")
    assert parse_terms(q, "2026-10-06").shared_cap.amount_usd == 110
    assert parse_terms(q, "2026-10-01").shared_cap.amount_usd == 133


def test_test_costs_and_thresholds():
    t = parse_terms("Require at least 9 confirmed outcomes before funding an unproven option. A useful comparison "
                    "requires at least $27 of media per arm plus a one-time $6 setup fee.", "2026-01-01")
    assert (t.min_confirmed_outcomes, t.test_cost_per_arm_usd, t.test_setup_fee_usd) == (9, 27, 6)
