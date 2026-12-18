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


def test_html_report_escapes_transcript(tmp_path):
    from decision_simulator.report import write_html_report
    report = build_report("<b>Study</b>", ["A", "B"], "", 1,
                          ["Future You: A: <script>alert(1)</script>"], "0.11.0")
    path = write_html_report(report, tmp_path / "r.html")
    text = path.read_text(encoding="utf-8")
    assert "<script>" not in text
    assert "&lt;script&gt;" in text and "&lt;b&gt;Study&lt;/b&gt;" in text


def test_resume_extends_saved_debate(tmp_path, capsys):
    path = _save(tmp_path, "one.json", "Study or work")
    assert main(["--demo", "--resume", str(path), "--extra-rounds", "1", "--json"]) == 0
    out = capsys.readouterr().out
    assert '"rounds": 2' in out
    assert out.count("Demo reply") == 2


def test_compare_two_reports(tmp_path, capsys):
    left = _save(tmp_path, "a.json", "Study or work")
    right = _save(tmp_path, "b.json", "Study or travel")
    assert main(["--compare", str(left), str(right)]) == 0
    out = capsys.readouterr().out
    assert "Study or work | Study or travel" in out
    assert "Shared options: A, B" in out
