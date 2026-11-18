import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_case_schema_declares_supported_values() -> None:
    schema = json.loads((ROOT / "schemas" / "case.schema.json").read_text())
    assert schema["properties"]["case_type"]["enum"] == [
        "actively-exploited-vulnerability", "severe-incident"
    ]
    assert schema["properties"]["reportability"]["enum"] == [
        "not-assessed", "reportable", "not-reportable"
    ]


def test_store_schema_references_case_schema() -> None:
    schema = json.loads((ROOT / "schemas" / "case-store.schema.json").read_text())
    assert schema["properties"]["schema_version"]["const"] == 1
    assert schema["properties"]["cases"]["items"]["$ref"] == "case.schema.json"
