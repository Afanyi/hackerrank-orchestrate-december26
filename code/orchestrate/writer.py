"""CSV writer for the output contract: UTF-8, LF, compact single-line JSON cells."""
from __future__ import annotations

import csv
import json
from pathlib import Path

HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]


def write_output(rows: list[dict], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(HEADER)
        for row in rows:
            writer.writerow([
                json.dumps(row[col], ensure_ascii=False, separators=(",", ":")) if col.endswith("_json") else row[col]
                for col in HEADER
            ])
