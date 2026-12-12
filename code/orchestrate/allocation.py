"""Pure allocation rules: eligibility, spend caps, secondary gate and greedy funding by the primary metric."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .data import Dataset
from .metrics import PairMetrics, meets_limit, pair_metrics
from .request_terms import RequestTerms

_CONTRIBUTION = re.compile(r"Contribution is \$([\d.]+) per qualifying order")


@dataclass
class Candidate:
    metrics: PairMetrics
    scope: dict
    eligible: bool
    meets_limit: bool | None
    ad_cap: float | None = None
    limit_ids: list[str] = field(default_factory=list)
    unit_value: float | None = None
    limit_reason: str = ""
    rejection: str | None = None

    @property
    def fundable(self) -> bool:
        return self.rejection is None

    def score(self, objective: str) -> float:
        """Higher is better. Every objective reduces to value per dollar of observed spend."""
        m = self.metrics
        if objective == "net_value" and self.unit_value is not None:
            return (self.unit_value * m.outcomes - m.spend) / m.spend
        return m.outcomes / m.spend


@dataclass
class Plan:
    allocations: list[dict]
    unallocated: float
    candidates: list[Candidate]


def _ad_cap(ds: Dataset, request: dict, pm: PairMetrics) -> tuple[float | None, list[str], str]:
    limits = [l for l in ds.ad_limits(pm.scope_id, request["as_of"])
              if l["ad_id"] == pm.ad_id and l["effective_on"] <= request["as_of"]]
    if not limits:
        return None, [], ""
    latest = max(limits, key=lambda l: (l["reported_on"], l["effective_on"]))
    caps = []
    if latest["max_spend_usd"] is not None:
        caps.append(latest["max_spend_usd"])
    if latest["remaining_capacity"] is not None and pm.cost_per_outcome:
        # A unit capacity converts to dollars at the observed cost per outcome.
        caps.append(math.floor(latest["remaining_capacity"] * pm.cost_per_outcome))
    return (min(caps) if caps else None), [latest["limit_id"]], latest["reason"]


def build_candidates(ds: Dataset, request: dict, terms: RequestTerms) -> list[Candidate]:
    default_value = float(request["outcome_value_usd"]) if request.get("outcome_value_usd") else None
    candidates = []
    for scope in ds.scopes_for_case(request["case_id"]):
        for pm in pair_metrics(ds, request, scope["scope_id"]):
            cap, limit_ids, reason = _ad_cap(ds, request, pm)
            c = Candidate(pm, scope, bool(scope["eligible"]), meets_limit(pm, request), cap, limit_ids,
                          terms.unit_values.get(pm.ad_id, default_value), reason)
            if m := _CONTRIBUTION.search(reason):
                c.unit_value = float(m.group(1)) - float(request.get("incentive_cost_usd") or 0)
            c.rejection = _rejection(c, ds, terms)
            candidates.append(c)
    return candidates


def _rejection(c: Candidate, ds: Dataset, terms: RequestTerms) -> str | None:
    ad = ds.ad(c.metrics.ad_id)
    if ad is None or ad["ad_source"] != "campaign":
        return "peer ad: benchmark only"
    if not c.eligible:
        return "scope not eligible"
    if c.metrics.outcome_status != "confirmed" or not c.metrics.outcomes:
        return f"primary {c.metrics.outcome_status}"
    if c.metrics.sec_status != "confirmed":
        return f"secondary {c.metrics.sec_status}"
    if not c.meets_limit:
        return "fails secondary limit"
    if terms.min_confirmed_outcomes and c.metrics.outcomes < terms.min_confirmed_outcomes:
        return f"fewer than {terms.min_confirmed_outcomes} confirmed outcomes"
    if c.ad_cap == 0:
        return "ad limit is zero"
    return None


def projected_outcomes(c: Candidate, amount: float) -> int:
    """Whole outcomes a block of `amount` would buy at the pair's historical outcomes per dollar."""
    return math.floor(amount * c.metrics.outcomes / c.metrics.spend)


def block_value(c: Candidate, amount: float, objective: str) -> float:
    outcomes = projected_outcomes(c, amount)
    if objective == "net_value":
        return outcomes * (c.unit_value or 0) - amount
    return outcomes


def allocate(candidates: list[Candidate], budget: float, objective: str, terms: RequestTerms) -> Plan:
    fundable = [c for c in candidates if c.fundable]
    if terms.single_block or terms.full_budget_alternatives:
        return _allocate_one_block(fundable, candidates, budget, objective)
    remaining = budget
    scope_room = {c.scope["scope_id"]: c.scope["max_spend_usd"] for c in candidates}
    shared_room = terms.shared_cap.amount_usd if terms.shared_cap else None
    shared_ads = set(terms.shared_cap.ad_ids) if terms.shared_cap else set()
    allocations = []
    for c in sorted(fundable, key=lambda c: -c.score(objective)):
        sid, ad_id = c.scope["scope_id"], c.metrics.ad_id
        caps = [remaining]
        if scope_room[sid] is not None:
            caps.append(scope_room[sid])
        if c.ad_cap is not None:
            caps.append(c.ad_cap)
        if ad_id in shared_ads:
            caps.append(shared_room)
        amount = math.floor(min(caps))
        if amount <= 0:
            continue
        allocations.append({"ad_variant_id": ad_id, "scope": {"scope_id": sid}, "allocation_usd": amount})
        remaining -= amount
        if scope_room[sid] is not None:
            scope_room[sid] -= amount
        if ad_id in shared_ads:
            shared_room -= amount
    return Plan(allocations, round(remaining, 2), candidates)


def _allocate_one_block(fundable: list[Candidate], candidates: list[Candidate], budget: float, objective: str) -> Plan:
    """Indivisible blocks: fund at most one, at its signed amount, if it has positive value."""
    best, best_value = None, 0.0
    for c in fundable:
        amount = c.ad_cap if c.ad_cap is not None else budget
        if amount > budget or (c.scope["max_spend_usd"] is not None and amount > c.scope["max_spend_usd"]):
            continue
        value = block_value(c, amount, objective)
        if value > best_value:
            best, best_value = c, value
    if best is None:
        return Plan([], budget, candidates)
    amount = best.ad_cap if best.ad_cap is not None else budget
    amount = int(amount) if float(amount).is_integer() else amount
    allocation = {"ad_variant_id": best.metrics.ad_id, "scope": {"scope_id": best.scope["scope_id"]},
                  "allocation_usd": amount}
    return Plan([allocation], round(budget - amount, 2), candidates)
