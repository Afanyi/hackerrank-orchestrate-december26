"""Generate output.csv: one campaign allocation plan per marketing request."""
from __future__ import annotations

import argparse
from pathlib import Path

from orchestrate.allocation import allocate, build_candidates
from orchestrate.assemble import build_row
from orchestrate.data import Dataset, read_requests
from orchestrate.request_terms import parse_terms
from orchestrate.writer import write_output

REPO_ROOT = Path(__file__).resolve().parent.parent


def plan_request(ds: Dataset, request: dict) -> dict:
    terms = parse_terms(request["question"], request["as_of"])
    candidates = build_candidates(ds, request, terms)
    plan = allocate(candidates, float(request["budget_usd"] or 0), request["objective"], terms)
    return build_row(ds, plan, request, terms)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=REPO_ROOT / "dataset")
    parser.add_argument("--requests", type=Path, default=None, help="defaults to <dataset>/marketing_requests.csv")
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "output.csv")
    parser.add_argument("--case", action="append", help="only run these case_ids")
    parser.add_argument("--no-llm", action="store_true", help="deterministic plans only (no model calls)")
    args = parser.parse_args()

    ds = Dataset(args.dataset)
    requests = read_requests(args.requests or args.dataset / "marketing_requests.csv")
    if args.case:
        requests = [r for r in requests if r["case_id"] in args.case]
    rows = [plan_request(ds, r) for r in requests]
    write_output(rows, args.output)
    print(f"wrote {len(rows)} plans to {args.output}")


if __name__ == "__main__":
    main()
