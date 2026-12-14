"""Read-only access to the kickoff dataset, with `as_of` cutoff filtering."""
from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

TABLES = (
    "ab_tests", "ad_limits", "ads", "case_scopes", "delivery_report",
    "outcome_reports", "secondary_reports", "video_segment_metrics",
)


def _read_table(path: Path, table: str) -> list[dict]:
    # mode=ro: the solution must never modify the supplied inputs.
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(f'SELECT * FROM "{table}"')]
    finally:
        conn.close()


def read_requests(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@dataclass
class Dataset:
    root: Path

    @cached_property
    def tables(self) -> dict[str, list[dict]]:
        return {t: _read_table(self.root / f"{t}.sqlite", t) for t in TABLES}

    @cached_property
    def source_dates(self) -> dict[str, str | None]:
        """Every citable record ID mapped to the date it became visible (None if undated)."""
        index: dict[str, str | None] = {}
        dated = {"ab_tests": ("comparison_id", "reported_on"), "ad_limits": ("limit_id", "reported_on"),
                 "delivery_report": ("delivery_id", "delivery_date"), "outcome_reports": ("report_id", "reported_on"),
                 "secondary_reports": ("report_id", "reported_on"),
                 "video_segment_metrics": ("segment_report_id", "reported_on")}
        for table, (id_col, date_col) in dated.items():
            for row in self.tables[table]:
                prev = index.get(row[id_col])
                index[row[id_col]] = min(filter(None, (prev, row[date_col])))
        for row in self.tables["ads"]:
            index[row["ad_id"]] = None
        for row in self.tables["case_scopes"]:
            index[row["scope_id"]] = None
            if row["case_id"]:
                index[row["case_id"]] = None
        return index

    def source_visible(self, source_id: str, as_of: str) -> bool:
        if source_id not in self.source_dates:
            return False
        date = self.source_dates[source_id]
        return date is None or date <= as_of

    def brief(self, campaign_id: str) -> str:
        for path in sorted((self.root / "campaign_briefs").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            if f"`{campaign_id}`" in text:
                return text
        return ""

    def scopes_for_case(self, case_id: str) -> list[dict]:
        return [s for s in self.tables["case_scopes"] if s["case_id"] == case_id]

    def scope(self, scope_id: str) -> dict | None:
        return next((s for s in self.tables["case_scopes"] if s["scope_id"] == scope_id), None)

    def ad(self, ad_id: str) -> dict | None:
        return next((a for a in self.tables["ads"] if a["ad_id"] == ad_id), None)

    def deliveries(self, scope_id: str, as_of: str) -> list[dict]:
        return [d for d in self.tables["delivery_report"]
                if d["scope_id"] == scope_id and d["delivery_date"] <= as_of]

    def outcome_reports(self, delivery_id: str, as_of: str) -> list[dict]:
        return [r for r in self.tables["outcome_reports"]
                if r["delivery_id"] == delivery_id and r["reported_on"] <= as_of]

    def secondary_reports(self, delivery_id: str, as_of: str) -> list[dict]:
        return [r for r in self.tables["secondary_reports"]
                if r["delivery_id"] == delivery_id and r["reported_on"] <= as_of]

    def ad_limits(self, scope_id: str, as_of: str) -> list[dict]:
        return [l for l in self.tables["ad_limits"]
                if l["scope_id"] == scope_id and l["reported_on"] <= as_of]

    def ab_tests_for(self, delivery_ids: set[str], as_of: str) -> list[dict]:
        ids = {r["comparison_id"] for r in self.tables["ab_tests"]
               if r["delivery_id"] in delivery_ids and r["reported_on"] <= as_of}
        return [r for r in self.tables["ab_tests"] if r["comparison_id"] in ids]

    def video_segments(self, delivery_id: str, as_of: str) -> list[dict]:
        rows = [r for r in self.tables["video_segment_metrics"]
                if r["delivery_id"] == delivery_id and r["reported_on"] <= as_of]
        return sorted(rows, key=lambda r: r["segment_start_ms"])

    def media_path(self, ad_id: str) -> Path | None:
        ad = self.ad(ad_id)
        if not ad or not ad["media_path"]:
            return None
        media_root = (self.root / "media").resolve()
        path = (self.root / ad["media_path"]).resolve()
        # Confine to dataset/media so a crafted media_path cannot escape it.
        return path if path.is_relative_to(media_root) and path.exists() else None
