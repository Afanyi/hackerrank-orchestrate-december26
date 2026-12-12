"""Tools the agent can call. Each wraps the deterministic evidence engine for one case.

Tools return facts; none of them lets the model set an amount. The only plan-changing tool,
`exclude_pair`, can withdraw funding from an (ad, scope) pair and re-runs the allocation.
"""
from __future__ import annotations

import mimetypes
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .allocation import Candidate, Plan, allocate, build_candidates
from .assemble import _num, completed_comparisons, primary_value, proposed_test
from .data import Dataset
from .request_terms import RequestTerms


@dataclass
class CaseContext:
    ds: Dataset
    request: dict
    terms: RequestTerms
    describe_media: object = None            # callable(bytes, mime, question) -> str, or None offline
    exclusions: list[dict] = field(default_factory=list)
    media_notes: list[dict] = field(default_factory=list)
    candidates: list[Candidate] = field(init=False)
    plan: Plan = field(init=False)

    def __post_init__(self) -> None:
        self.candidates = build_candidates(self.ds, self.request, self.terms)
        self.replan()

    def replan(self) -> None:
        budget = float(self.request["budget_usd"] or 0)
        self.plan = allocate(self.candidates, budget, self.request["objective"], self.terms)

    def candidate(self, ad_id: str, scope_id: str) -> Candidate | None:
        return next((c for c in self.candidates if c.metrics.ad_id == ad_id and c.metrics.scope_id == scope_id), None)


def _candidate_row(ctx: CaseContext, c: Candidate) -> dict:
    m = c.metrics
    return {
        "ad_id": m.ad_id, "scope_id": m.scope_id, "region": c.scope["region"], "eligible": c.eligible,
        "scope_cap_usd": c.scope["max_spend_usd"], "ad_cap_usd": c.ad_cap, "ad_limit_ids": c.limit_ids,
        "ad_limit_reason": c.limit_reason or None, "delivery_ids": m.delivery_ids, "spend_usd": _num(m.spend),
        "outcomes": m.outcomes, "outcome_status": m.outcome_status, "pending_outcome_until": m.pending_outcome_until,
        "primary_value": _num(primary_value(c, ctx.request["objective"])),
        "secondary_rate_pct": _num(m.secondary_rate), "secondary_counts": [m.sec_numerator, m.sec_denominator],
        "secondary_status": m.sec_status, "pending_secondary_until": m.pending_secondary_until,
        "meets_limit": c.meets_limit, "not_funded_because": c.rejection,
    }


def fact_pack(ctx: CaseContext) -> dict:
    """Everything the agent needs for a typical case, so most cases finish in one or two calls."""
    r = ctx.request
    comparisons, _ = completed_comparisons(ctx.ds, ctx.plan, r)
    campaign_ads = sorted({c.metrics.ad_id for c in ctx.candidates if c.rejection != "peer ad: benchmark only"})
    peer_ads = [a["ad_id"] for a in ctx.ds.tables["ads"]
                if a["campaign_id"] == r["campaign_id"] and a["ad_source"] == "peer"]
    video_deliveries = sorted({s["delivery_id"] for s in ctx.ds.tables["video_segment_metrics"]
                               if s["delivery_id"] in {d for c in ctx.candidates for d in c.metrics.delivery_ids}})
    return {
        "request": {k: r[k] for k in ("case_id", "campaign_id", "as_of", "decision_deadline", "budget_usd", "objective",
                                      "success_event", "outcome_value_usd", "incentive_cost_usd", "secondary_metric",
                                      "secondary_operator", "secondary_limit_pct")},
        "parsed_terms": ctx.terms.model_dump(exclude_defaults=True),
        "campaign_brief": ctx.ds.brief(r["campaign_id"]),
        "candidates": [_candidate_row(ctx, c) for c in ctx.candidates if c.eligible],
        "ineligible_scopes": sorted({c.scope["scope_id"] for c in ctx.candidates if not c.eligible}),
        "computed_plan": {"allocations": ctx.plan.allocations, "unallocated_usd": _num(ctx.plan.unallocated)},
        "completed_comparisons": comparisons,
        "proposed_test_costing": proposed_test(ctx.plan, r, ctx.terms),
        "campaign_ads": {a: _ad_summary(ctx, a) for a in campaign_ads},
        "peer_ads": peer_ads,
        "deliveries_with_video_segments": video_deliveries,
    }


def _ad_summary(ctx: CaseContext, ad_id: str) -> dict:
    ad = ctx.ds.ad(ad_id) or {}
    return {"copy": ad.get("ad_copy"), "cta": ad.get("cta"), "media": ad.get("media_path") or None,
            "source": ad.get("ad_source"), "brand": ad.get("brand")}


# --- tool implementations -------------------------------------------------------------------

def get_ad_creative(ctx: CaseContext, ad_id: str) -> dict:
    if ctx.ds.ad(ad_id) is None:
        return {"error": f"unknown ad_id {ad_id}"}
    limits = [l for l in ctx.ds.tables["ad_limits"] if l["ad_id"] == ad_id and l["reported_on"] <= ctx.request["as_of"]
              and l["scope_id"] in {c.scope["scope_id"] for c in ctx.candidates}]
    return {"ad_id": ad_id, **_ad_summary(ctx, ad_id), "ad_limits": limits}


def inspect_media(ctx: CaseContext, ad_id: str, question: str) -> dict:
    path = ctx.ds.media_path(ad_id)
    if path is None:
        return {"error": f"{ad_id} has no media file"}
    if ctx.describe_media is None:
        return {"error": "media inspection unavailable in offline mode"}
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    prompt = ("Describe only what is visibly or audibly present. Give timestamps (mm:ss) for video moments and quote "
              "on-screen text exactly. Question: " + question)
    note = ctx.describe_media(path.read_bytes(), mime, prompt)
    ctx.media_notes.append({"ad_id": ad_id, "question": question, "observation": note})
    return {"ad_id": ad_id, "media": path.name, "observation": note}


def get_video_segments(ctx: CaseContext, delivery_id: str) -> dict:
    rows = ctx.ds.video_segments(delivery_id, ctx.request["as_of"])
    for r in rows:
        r["cta_clicks_per_100_playbacks"] = (round(100 * r["cta_clicks"] / r["playbacks_at_start"], 2)
                                             if r["cta_clicks"] is not None and r["playbacks_at_start"] else None)
    return {"delivery_id": delivery_id, "segments": rows}


def get_delivery_reports(ctx: CaseContext, delivery_id: str) -> dict:
    """Raw records for one delivery (any scope), e.g. an archive or peer extract cited in the question."""
    as_of = ctx.request["as_of"]
    delivery = next((d for d in ctx.ds.tables["delivery_report"] if d["delivery_id"] == delivery_id), None)
    if delivery is None:
        return {"error": f"unknown delivery_id {delivery_id}"}
    return {"delivery": delivery, "scope": ctx.ds.scope(delivery["scope_id"]),
            "ad": _ad_summary(ctx, delivery["ad_id"]),
            "outcome_reports": ctx.ds.outcome_reports(delivery_id, as_of),
            "secondary_reports": ctx.ds.secondary_reports(delivery_id, as_of)}


def exclude_pair(ctx: CaseContext, ad_id: str, scope_id: str, reason: str, source_id: str) -> dict:
    c = ctx.candidate(ad_id, scope_id)
    if c is None:
        return {"error": f"{ad_id} has no delivery in {scope_id}"}
    limit_ids = {l["limit_id"] for l in ctx.ds.ad_limits(scope_id, ctx.request["as_of"]) if l["ad_id"] == ad_id}
    if not reason.strip() or source_id not in limit_ids:
        return {"error": f"not withdrawn: an exclusion must cite an ad-limit record for {ad_id} in {scope_id} "
                         f"visible at the cutoff ({sorted(limit_ids) or 'none exist'}). Hypothetical stress tests "
                         f"or preferences do not withdraw funding; discuss them in the rationale instead."}
    if c.rejection is None:
        c.rejection = f"excluded: {reason.strip()}"
        ctx.exclusions.append({"ad_variant_id": ad_id, "scope_id": scope_id, "reason": reason.strip(),
                               "source_id": source_id})
        ctx.replan()
    return {"computed_plan": {"allocations": ctx.plan.allocations, "unallocated_usd": _num(ctx.plan.unallocated)}}


TOOL_SPECS = [
    {"name": "get_ad_creative", "description": "Copy, CTA, media path and ad-limit records (with reason text) for one ad.",
     "parameters": {"type": "object", "properties": {"ad_id": {"type": "string"}}, "required": ["ad_id"]}},
    {"name": "inspect_media", "description": "Look at an ad's image or video and answer a specific visual question. "
                                             "Use only when a creative detail could change funding or the test design.",
     "parameters": {"type": "object", "properties": {"ad_id": {"type": "string"}, "question": {"type": "string"}},
                    "required": ["ad_id", "question"]}},
    {"name": "get_video_segments", "description": "Timestamped playback retention and CTA clicks for a delivery's video.",
     "parameters": {"type": "object", "properties": {"delivery_id": {"type": "string"}}, "required": ["delivery_id"]}},
    {"name": "get_delivery_reports", "description": "Delivery, scope, ad and reports for any delivery_id, including "
                                                    "archive or peer deliveries named in the question.",
     "parameters": {"type": "object", "properties": {"delivery_id": {"type": "string"}}, "required": ["delivery_id"]}},
    {"name": "exclude_pair", "description": "Withdraw funding from an (ad, scope) pair when its ad-limit record (cited "
                                           "by limit_id) shows the creative as served cannot run there. "
                                           "Returns the recomputed plan. Cannot add or raise funding.",
     "parameters": {"type": "object", "properties": {"ad_id": {"type": "string"}, "scope_id": {"type": "string"},
                                                     "reason": {"type": "string"}, "source_id": {"type": "string"}},
                    "required": ["ad_id", "scope_id", "reason", "source_id"]}},
    {"name": "submit_plan", "description": "Submit the narrative for the computed plan. Call exactly once at the end.",
     "parameters": {"type": "object", "properties": {
         "rationale": {"type": "string", "description": "2-4 sentences. Use only numbers present in the facts."},
         "creative_recommendations": {"type": "array", "items": {"type": "object", "properties": {
             "ad_variant_id": {"type": "string", "nullable": True}, "element": {"type": "string"},
             "proposed_change": {"type": "string"}, "reference": {"type": "string"},
             "reason": {"type": "string"}, "source_id": {"type": "string"}},
             "required": ["element", "proposed_change", "reason", "source_id"]}},
         "proposed_test": {"type": "object", "nullable": True, "properties": {
             "arms": {"type": "array", "items": {"type": "string"}},
             "varied": {"type": "array", "items": {"type": "string"}},
             "held_fixed": {"type": "array", "items": {"type": "string"}},
             "decision_rule": {"type": "string"}},
             "required": ["arms", "varied", "held_fixed", "decision_rule"]},
         "evidence_notes": {"type": "array", "items": {"type": "object", "properties": {
             "source_id": {"type": "string"}, "detail": {"type": "string"}}, "required": ["source_id", "detail"]}},
     }, "required": ["rationale", "creative_recommendations", "evidence_notes"]}},
]

TOOL_FUNCTIONS = {"get_ad_creative": get_ad_creative, "inspect_media": inspect_media,
                  "get_video_segments": get_video_segments, "get_delivery_reports": get_delivery_reports,
                  "exclude_pair": exclude_pair}


# --- evidence gathering for single-call providers (no tool loop) ------------------------------

_CREATIVE_QUESTION = re.compile(
    r"creative|test|timestamp|opening|image|photo|video|wording|copy|peer|benchmark|reference extract|"
    r"past campaign|headline|cue|caption|message|frame|still|scene", re.I)
_ROUTINE_LIMIT = re.compile(
    r"^(Placement approval|Current signed spend|Current approved ceiling|Next allocation window|Earlier provisional|"
    r"Approved local backup|Revised placement|Provisional clearance|Signed placement clearance|Updated operations "
    r"approval|Provisional allocation|Next release|Signed indivisible|Signed account finance|Next-cycle)")
MAX_IMAGES = 6


def needs_model(ctx: CaseContext) -> bool:
    """True when the case asks about creatives/tests/benchmarks or a limit carries a creative rule.
    Other cases are fully decided by the evidence engine and keep the deterministic narrative."""
    t = ctx.terms
    if _CREATIVE_QUESTION.search(ctx.request["question"]) or t.reference_delivery or t.zero_count_test_ad:
        return True
    return any(c.limit_reason and not _ROUTINE_LIMIT.match(c.limit_reason) for c in ctx.candidates if c.eligible)


def video_frames(ctx: CaseContext, ad_id: str, frames_dir: Path, seconds: list[float]) -> list[tuple[Path, float]]:
    """Still frames from an ad's video at the given offsets, cached on disk."""
    path = ctx.ds.media_path(ad_id)
    if path is None or path.suffix.lower() != ".mp4":
        return []
    frames_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for s in seconds:
        frame = frames_dir / f"{ad_id}_{int(s * 1000)}ms.jpg"
        if not frame.exists():
            subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{s:.3f}", "-i", str(path), "-frames:v", "1",
                            "-vf", "scale=640:-2", "-y", str(frame)], check=False, timeout=60)
        if frame.exists():
            out.append((frame, s))
    return out


def gather_context(ctx: CaseContext, frames_dir: Path) -> tuple[dict, list[Path], list[str]]:
    """Pre-run every tool a careful analyst would call, so one model call has the full evidence.
    Returns (extra facts, images to attach, image captions)."""
    extra: dict = {}
    funded = {a["ad_variant_id"] for a in ctx.plan.allocations}
    relevant_ads = sorted({c.metrics.ad_id for c in ctx.candidates if c.eligible and c.rejection != "peer ad: benchmark only"},
                          key=lambda a: (a not in funded, a))
    extra["ad_limits_by_ad"] = {a: get_ad_creative(ctx, a)["ad_limits"] for a in relevant_ads}
    segments = {}
    for c in ctx.candidates:
        for d in c.metrics.delivery_ids:
            rows = get_video_segments(ctx, d)["segments"]
            if rows:
                segments[d] = {"ad_id": c.metrics.ad_id, "segments": rows}
    extra["video_segments"] = segments
    if ctx.terms.reference_delivery:
        extra["reference_delivery"] = get_delivery_reports(ctx, ctx.terms.reference_delivery)
    peers = [a for a in ctx.ds.tables["ads"] if a["campaign_id"] == ctx.request["campaign_id"] and a["ad_source"] == "peer"]
    extra["peer_ads"] = {a["ad_id"]: _ad_summary(ctx, a["ad_id"]) for a in peers}

    images: list[Path] = []
    captions: list[str] = []
    if needs_model(ctx):
        wanted = relevant_ads + ([a["ad_id"] for a in peers] if re.search(r"peer", ctx.request["question"], re.I) else [])
        for ad_id in wanted:
            if len(images) >= MAX_IMAGES:
                break
            path = ctx.ds.media_path(ad_id)
            if path is None:
                continue
            if path.suffix.lower() in (".jpg", ".jpeg", ".png"):
                images.append(path)
                captions.append(f"image {len(images)}: {ad_id} creative ({path.name})")
                continue
            starts = sorted({r["segment_start_ms"] / 1000 for seg in segments.values() if seg["ad_id"] == ad_id
                             for r in seg["segments"]}) or [0.0, 2.0, 4.0]
            for frame, s in video_frames(ctx, ad_id, frames_dir, (starts + [s + 0.5 for s in starts])[:3]):
                if len(images) >= MAX_IMAGES:
                    break
                images.append(frame)
                captions.append(f"image {len(images)}: {ad_id} video frame at {int(s // 60):02d}:{s % 60:04.1f}")
    return extra, images, captions
