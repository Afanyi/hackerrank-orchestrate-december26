"""Turn a computed plan into the output-contract fields.

Everything numeric here comes from the evidence engine. The template rationale is the
deterministic fallback; the agent may replace narrative fields, never numbers.
"""
from __future__ import annotations

from .allocation import Candidate, Plan, projected_outcomes
from .data import Dataset
from .request_terms import RequestTerms

UNITS = {"cost_per_outcome": "USD", "net_value": "USD", "max_confirmed_outcomes": "count"}


def _num(x: float | None) -> float | int | None:
    if x is None:
        return None
    return int(x) if float(x).is_integer() else round(x, 2)


def primary_value(c: Candidate, objective: str) -> float | None:
    m = c.metrics
    if m.outcome_status != "confirmed":
        return None
    if objective == "net_value":
        return None if c.unit_value is None else round(c.unit_value * m.outcomes - m.spend, 2)
    if objective == "max_confirmed_outcomes":
        return m.outcomes
    return m.cost_per_outcome


def decision_metrics(plan: Plan, request: dict) -> list[dict]:
    objective = request["objective"]
    rows = []
    for c in plan.candidates:
        if not c.eligible or c.rejection == "peer ad: benchmark only":
            continue
        m = c.metrics
        value = primary_value(c, objective)
        rows.append({
            "ad_variant_id": m.ad_id,
            "scope": {"scope_id": m.scope_id},
            "spend_usd": _num(m.spend),
            "qualifying_outcomes": m.outcomes if m.outcome_status == "confirmed" else None,
            "primary": {"name": objective, "value": _num(value), "unit": UNITS[objective],
                        "status": m.outcome_status if value is not None or m.outcome_status != "confirmed" else "unavailable"},
            "secondary": {"name": request["secondary_metric"], "value": _num(m.secondary_rate), "unit": "percent",
                          "numerator": m.sec_numerator if m.sec_status == "confirmed" else None,
                          "denominator": m.sec_denominator,
                          "status": m.sec_status, "operator": request["secondary_operator"],
                          "limit": _num(float(request["secondary_limit_pct"])), "meets_limit": c.meets_limit},
        })
    return rows


def completed_comparisons(ds: Dataset, plan: Plan, request: dict) -> tuple[list[dict], list[dict]]:
    """Analyzed A/B tests touching the case's deliveries, with both arms' metrics."""
    by_delivery = {d: c for c in plan.candidates for d in c.metrics.delivery_ids}
    rows = ds.ab_tests_for(set(by_delivery), request["as_of"])
    comparisons, refs = [], []
    for cid in sorted({r["comparison_id"] for r in rows}):
        arms = [r for r in rows if r["comparison_id"] == cid]
        arm_notes = []
        for a in arms:
            c = by_delivery.get(a["delivery_id"])
            if c is None:
                continue
            m = c.metrics
            arm_notes.append(f'{a["arm_id"]} ({m.ad_id}): cost per outcome '
                             f'{"$%s" % _num(m.cost_per_outcome) if m.cost_per_outcome else m.outcome_status}, '
                             f'{request["secondary_metric"]} '
                             f'{"%s%%" % _num(m.secondary_rate) if m.secondary_rate is not None else m.sec_status}')
        comparisons.append({
            "status": "analyzed", "comparison_id": cid, "arms": [a["arm_id"] for a in arms],
            "varied": [arms[0]["changed_element"]], "held_fixed": [arms[0]["held_fixed"]],
            "finding": "; ".join(arm_notes) + ".",
        })
        refs.append({"source_id": cid, "detail": "Completed comparison reported on " + arms[0]["reported_on"]})
    return comparisons, refs


def proposed_test(plan: Plan, request: dict, terms: RequestTerms) -> dict | None:
    if terms.test_cost_per_arm_usd is None and not terms.zero_count_test_ad:
        return None
    funded = plan.allocations[0]["ad_variant_id"] if plan.allocations else None
    base = terms.zero_count_test_ad or funded
    test = {
        "status": "proposed", "comparison_id": None,
        "arms": [f"A: {base} as served", f"B: {base} with one creative change"],
        "varied": ["one creative element"],
        "held_fixed": ["audience", "placement", "offer", "CTA", "dates", "media budget per arm"],
        "decision_rule": (f"Switch to B only if its {request['objective'].replace('_', ' ')} beats A and "
                          f"{request['secondary_metric']} stays {request['secondary_operator']} "
                          f"{_num(float(request['secondary_limit_pct']))}%."),
    }
    if terms.test_cost_per_arm_usd is not None:
        cost = 2 * terms.test_cost_per_arm_usd + (terms.test_setup_fee_usd or 0)
        test.update(estimated_cost_usd=_num(cost), available_for_test_usd=_num(plan.unallocated),
                    fits_budget=cost <= plan.unallocated)
    return test


def evidence_refs(ds: Dataset, plan: Plan, request: dict) -> list[dict]:
    refs = [{"source_id": request["case_id"],
             "detail": f"Budget ${_num(float(request['budget_usd']))}, cutoff {request['as_of']}, "
                       f"{request['secondary_metric']} {request['secondary_operator']} "
                       f"{_num(float(request['secondary_limit_pct']))}%"}]
    seen_scopes = set()
    for c in plan.candidates:
        if not c.eligible or c.rejection == "peer ad: benchmark only":
            continue
        sid = c.scope["scope_id"]
        if sid not in seen_scopes:
            seen_scopes.add(sid)
            cap = c.scope["max_spend_usd"]
            refs.append({"source_id": sid, "detail": f"Eligible placement in {c.scope['region'] or c.scope['country']}"
                                                     + (f", spend cap ${_num(cap)}" if cap is not None else "")})
        for rid in c.metrics.outcome_report_ids:
            refs.append({"source_id": rid, "detail": f"Qualifying outcome report for {c.metrics.ad_id} in {sid}"})
        for rid in c.metrics.sec_report_ids:
            refs.append({"source_id": rid, "detail": f"{request['secondary_metric']} report for {c.metrics.ad_id} in {sid}"})
        for lid in c.limit_ids:
            refs.append({"source_id": lid, "detail": f"Ad limit for {c.metrics.ad_id} in {sid}: {c.limit_reason[:120]}"})
    return refs


def template_rationale(plan: Plan, request: dict, terms: RequestTerms) -> str:
    budget = _num(float(request["budget_usd"]))
    if not plan.allocations:
        fundable = [c for c in plan.candidates if c.fundable]
        reasons = sorted({c.rejection for c in plan.candidates if c.eligible and c.rejection
                          and c.rejection != "peer ad: benchmark only"})
        if not fundable:
            why = ", ".join(reasons) or "no eligible placement has evidence"
            return (f"No placement is fundable today, so all ${budget} stays unallocated. "
                    f"Blocking reasons at the {request['as_of']} cutoff: {why}.")
        best = ", ".join(sorted({f"{c.metrics.ad_id} in {c.scope['region'] or c.scope['scope_id']}" for c in fundable}))
        if float(request["budget_usd"] or 0) <= 0:
            cause = "there is no budget to place"
        elif terms.single_block or terms.full_budget_alternatives:
            cause = ("no complete block fits the budget with a positive "
                     + ("net value" if request["objective"] == "net_value" else "projected outcome count"))
        else:
            cause = "their remaining spend caps are $0"
        return (f"{best} passed the evidence and secondary checks, but nothing is booked because {cause}; "
                f"all ${budget} stays unallocated.")
    by_pair = {(c.metrics.ad_id, c.metrics.scope_id): c for c in plan.candidates}
    parts = []
    for a in plan.allocations:
        c = by_pair[(a["ad_variant_id"], a["scope"]["scope_id"])]
        rate = _num(c.metrics.secondary_rate)
        metric = (f"{projected_outcomes(c, a['allocation_usd'])} projected outcomes"
                  if terms.single_block or terms.full_budget_alternatives
                  else f"${_num(c.metrics.cost_per_outcome)} per confirmed outcome")
        parts.append(f"${a['allocation_usd']} to {a['ad_variant_id']} in {c.scope['region'] or c.scope['scope_id']} "
                     f"({metric}, {request['secondary_metric']} {rate}% vs limit "
                     f"{request['secondary_operator']} {_num(float(request['secondary_limit_pct']))}%)")
    text = f"Fund {'; '.join(parts)}."
    excluded: dict[str, int] = {}
    for c in plan.candidates:
        if c.eligible and c.rejection and c.rejection != "peer ad: benchmark only":
            excluded[c.rejection] = excluded.get(c.rejection, 0) + 1
    if excluded:
        text += " Not funded: " + ", ".join(f"{n} option{'s' if n > 1 else ''} with {r}" for r, n in sorted(excluded.items())) + "."
    if plan.unallocated > 0:
        why = ("only one complete block can be booked" if terms.single_block or terms.full_budget_alternatives
               else "every fundable placement has reached its spend cap")
        text += f" ${_num(plan.unallocated)} of ${budget} stays unallocated because {why}."
    else:
        text += f" The full ${budget} is committed."
    return text


def build_row(ds: Dataset, plan: Plan, request: dict, terms: RequestTerms) -> dict:
    comparisons, cmp_refs = completed_comparisons(ds, plan, request)
    if test := proposed_test(plan, request, terms):
        comparisons.append(test)
    return {
        "case_id": request["case_id"],
        "allocations_json": plan.allocations,
        "unallocated_budget_usd": _num(plan.unallocated),
        "decision_metrics_json": decision_metrics(plan, request),
        "creative_recommendations_json": [],
        "comparisons_json": comparisons,
        "evidence_refs_json": evidence_refs(ds, plan, request) + cmp_refs,
        "rationale": template_rationale(plan, request, terms),
    }
