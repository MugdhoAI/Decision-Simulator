from decision_simulator.cli import main
from decision_simulator.report import build_report, list_reports, write_report


def _save(folder, name, decision):
    report = build_report(decision, ["A", "B"], "", 1, ["Future You: A: hi"], "0.11.0")
    return write_report(report, folder / name)


def test_list_reports_skips_corrupt_files(tmp_path):
    _save(tmp_path, "one.json", "First")
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    found = list_reports(tmp_path)
    assert [report.decision for _, report in found] == ["First"]


def test_cli_list_and_show_report(tmp_path, capsys):
    path = _save(tmp_path, "one.json", "Study or work")
    assert main(["--list-reports", str(tmp_path)]) == 0
    assert "Study or work" in capsys.readouterr().out
    assert main(["--show-report", str(path)]) == 0
    assert "# Decision: Study or work" in capsys.readouterr().out
