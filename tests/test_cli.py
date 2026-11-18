import json

from cra_state_ledger.cli import main


def test_cli_product_case_assessment_and_report(tmp_path, capsys) -> None:
    store = str(tmp_path / "ledger.json")
    assert main(["--store", store, "product", "add", "--name", "Gateway"]) == 0
    product_id = capsys.readouterr().out.strip().split(": ", 1)[1]
    assert main([
        "--store", store, "case", "add", "--product-id", product_id,
        "--type", "severe-incident", "--title", "Severe event",
        "--aware-at", "2026-11-18T10:00:00+01:00",
    ]) == 0
    case_output = capsys.readouterr().out
    case_id = case_output.splitlines()[0].split(": ", 1)[1]
    assert "not-assessed" in case_output
    assert main([
        "--store", store, "case", "assess", case_id, "--value", "reportable",
        "--by", "Reviewer", "--reason", "Human determination",
    ]) == 0
    capsys.readouterr()
    assert main(["--store", store, "report", "--at", "2026-11-18T12:00:00+01:00"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["cases"][0]["reportability"] == "reportable"
    assert len(report["cases"][0]["deadlines"]) == 2


def test_cli_list_cases_works_with_empty_ledger(tmp_path, capsys) -> None:
    assert main(["--store", str(tmp_path / "ledger.json"), "case", "list"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_cli_rejects_submission_before_human_assessment(tmp_path, capsys) -> None:
    store = str(tmp_path / "ledger.json")
    main(["--store", store, "product", "add", "--name", "Gateway"])
    product_id = capsys.readouterr().out.strip().split(": ", 1)[1]
    main(["--store", store, "case", "add", "--product-id", product_id,
          "--type", "severe-incident", "--title", "Event",
          "--aware-at", "2026-11-18T10:00:00Z"])
    case_id = capsys.readouterr().out.splitlines()[0].split(": ", 1)[1]
    result = main(["--store", store, "case", "submit", case_id,
                   "--obligation", "early-warning"])
    assert result == 2
    assert "human marked the case reportable" in capsys.readouterr().err


def test_assessment_requires_reason(tmp_path, capsys) -> None:
    store = str(tmp_path / "ledger.json")
    main(["--store", store, "product", "add", "--name", "Gateway"])
    product_id = capsys.readouterr().out.strip().split(": ", 1)[1]
    main(["--store", store, "case", "add", "--product-id", product_id,
          "--type", "severe-incident", "--title", "Event",
          "--aware-at", "2026-11-18T10:00:00Z"])
    case_id = capsys.readouterr().out.splitlines()[0].split(": ", 1)[1]
    result = main(["--store", store, "case", "assess", case_id,
                   "--value", "not-reportable", "--by", "Reviewer"])
    assert result == 2
    assert "reason is required" in capsys.readouterr().err
