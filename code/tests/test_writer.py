import csv
import json

from orchestrate.writer import HEADER, write_output


def test_output_contract(tmp_path):
    row = {c: [] for c in HEADER if c.endswith("_json")}
    row.update(case_id="case_1", unallocated_budget_usd=0, rationale="Line, with \"quotes\".",
               allocations_json=[{"ad_variant_id": "ad_1", "scope": {"scope_id": "scope_1"}, "allocation_usd": 5}])
    path = tmp_path / "out.csv"
    write_output([row], path)
    raw = path.read_bytes()
    assert b"\r\n" not in raw
    parsed = list(csv.DictReader(open(path, encoding="utf-8")))
    assert list(parsed[0]) == HEADER
    assert json.loads(parsed[0]["allocations_json"])[0]["allocation_usd"] == 5
    assert ", " not in parsed[0]["allocations_json"]
