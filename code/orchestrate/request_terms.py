"""Structured terms stated in a request's free-text question.

`parse_terms` is the deterministic baseline. The agent can propose terms too, but they pass
through the same `RequestTerms` schema and are cross-checked against the question text.
"""
from __future__ import annotations

import re

from pydantic import BaseModel, Field

_MONEY = r"\$([\d,]+(?:\.\d+)?)"


class SharedCap(BaseModel):
    ad_ids: list[str]
    amount_usd: float
    effective_on: str | None = None


class RequestTerms(BaseModel):
    unit_values: dict[str, float] = Field(default_factory=dict, description="Contribution per qualifying unit by ad_id")
    min_confirmed_outcomes: int | None = None
    shared_cap: SharedCap | None = None
    single_block: bool = False
    full_budget_alternatives: bool = False
    test_cost_per_arm_usd: float | None = None
    test_setup_fee_usd: float | None = None
    zero_count_test_ad: str | None = None
    reference_delivery: str | None = None


def _money(s: str) -> float:
    return float(s.replace(",", ""))


def parse_terms(question: str, as_of: str) -> RequestTerms:
    t = RequestTerms()
    m = re.search(rf"are {_MONEY} per qualifying unit for (ad_\d+) and {_MONEY} for (ad_\d+)", question)
    if m:
        t.unit_values = {m.group(2): _money(m.group(1)), m.group(4): _money(m.group(3))}
    if m := re.search(r"Require at least (\d+) confirmed outcomes", question):
        t.min_confirmed_outcomes = int(m.group(1))
    if m := re.search(r"shared cap covers ((?:ad_\d+(?:,? and |, )?)+) together", question):
        ads = re.findall(r"ad_\d+", m.group(1))
        # Several caps can be published; the latest one effective by the cutoff applies.
        caps = [(d, _money(v)) for d, v in re.findall(rf"effective on (\d{{4}}-\d\d-\d\d) (?:was|is) {_MONEY}", question)
                if d <= as_of]
        if caps:
            date, amount = max(caps)
            t.shared_cap = SharedCap(ad_ids=ads, amount_usd=amount, effective_on=date)
    t.single_block = "Book at most one complete block" in question
    t.full_budget_alternatives = "full-budget alternatives" in question
    if m := re.search(rf"at least {_MONEY} of media per arm", question):
        t.test_cost_per_arm_usd = _money(m.group(1))
    elif m := re.search(rf"{_MONEY} of media for each arm", question):
        t.test_cost_per_arm_usd = _money(m.group(1))
    if m := re.search(rf"one-time {_MONEY} setup fee", question):
        t.test_setup_fee_usd = _money(m.group(1))
    if m := re.search(r"follow-up creative test for (ad_\d+) only if the current cohort has a settled count of zero", question):
        t.zero_count_test_ad = m.group(1)
    if m := re.search(r"Use (delivery_\d+) as the reference extract", question):
        t.reference_delivery = m.group(1)
    return t
