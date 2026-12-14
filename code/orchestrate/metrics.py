"""Primary and secondary metrics per (ad, scope), computed only from evidence visible at `as_of`."""
from __future__ import annotations

import operator
from dataclasses import dataclass, field

from .data import Dataset

OPERATORS = {"<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}


@dataclass
class PairMetrics:
    ad_id: str
    scope_id: str
    spend: float = 0.0
    outcomes: int | None = None
    outcome_status: str = "unavailable"
    outcome_report_ids: list[str] = field(default_factory=list)
    pending_outcome_until: str | None = None
    sec_numerator: int | None = None
    sec_denominator: int | None = None
    sec_status: str = "unavailable"
    sec_report_ids: list[str] = field(default_factory=list)
    pending_secondary_until: str | None = None
    delivery_ids: list[str] = field(default_factory=list)

    @property
    def cost_per_outcome(self) -> float | None:
        if self.outcome_status != "confirmed" or not self.outcomes:
            return None
        return round(self.spend / self.outcomes, 2)

    @property
    def secondary_rate(self) -> float | None:
        if self.sec_status != "confirmed" or not self.sec_denominator:
            return None
        return round(100 * self.sec_numerator / self.sec_denominator, 2)


# Exports that carry the event name but are not a qualifying-outcome count.
_NON_QUALIFYING = ("Operational dashboard export", "Dashboard placeholder", "Provisional")


def _latest(reports: list[dict], key: str, value: str) -> dict | None:
    matching = [r for r in reports if r[key] == value
                and not (r.get("measurement_definition") or "").startswith(_NON_QUALIFYING)]
    return max(matching, key=lambda r: r["reported_on"]) if matching else None


def pair_metrics(ds: Dataset, request: dict, scope_id: str) -> list[PairMetrics]:
    """One PairMetrics per ad delivered in the scope, aggregated over its deliveries."""
    as_of = request["as_of"]
    by_ad: dict[str, PairMetrics] = {}
    for d in ds.deliveries(scope_id, as_of):
        pm = by_ad.setdefault(d["ad_id"], PairMetrics(d["ad_id"], scope_id))
        pm.delivery_ids.append(d["delivery_id"])
        pm.spend += d["spend_usd"]
        _add_outcome(pm, _latest(ds.outcome_reports(d["delivery_id"], as_of), "event", request["success_event"]))
        _add_secondary(pm, _latest(ds.secondary_reports(d["delivery_id"], as_of), "metric", request["secondary_metric"]))
    return list(by_ad.values())


_STATUS_RANK = {"confirmed": 0, "pending": 1, "unavailable": 2}


def _worse(a: str, b: str) -> str:
    # A pair is only as settled as its least-settled delivery.
    return max(a, b, key=_STATUS_RANK.__getitem__)


def _add_outcome(pm: PairMetrics, report: dict | None) -> None:
    first = not pm.delivery_ids[:-1]
    if report is None:
        status = "unavailable"
    elif report["count"] is None:
        status = "pending"
        pm.pending_outcome_until = report["settles_on"]
    else:
        status = "confirmed"
        pm.outcomes = (pm.outcomes or 0) + report["count"]
    if report is not None:
        pm.outcome_report_ids.append(report["report_id"])
    pm.outcome_status = status if first else _worse(pm.outcome_status, status)


def _add_secondary(pm: PairMetrics, report: dict | None) -> None:
    first = not pm.delivery_ids[:-1]
    if report is None:
        status = "unavailable"
    elif report["numerator"] is None:
        status = "pending"
        pm.pending_secondary_until = report["settles_on"]
    else:
        status = "confirmed"
        pm.sec_numerator = (pm.sec_numerator or 0) + report["numerator"]
        pm.sec_denominator = (pm.sec_denominator or 0) + report["denominator"]
    if report is not None:
        pm.sec_report_ids.append(report["report_id"])
    pm.sec_status = status if first else _worse(pm.sec_status, status)


def meets_limit(pm: PairMetrics, request: dict) -> bool | None:
    rate = pm.secondary_rate
    if rate is None:
        return None
    return OPERATORS[request["secondary_operator"]](rate, float(request["secondary_limit_pct"]))
