import json

import pytest

from decision_simulator.report import DebateReport, build_report, write_markdown_report, write_report


def test_report_renders_markdown():
    report = build_report("D", ["A", "B"], "context", 2, ["A: yes", "B: no"], "0.9.0")
    text = report.to_markdown()
    assert "# Decision: D" in text
    assert "- Options:\n  - A\n  - B" in text
    assert "- Context: context" in text
    assert "- Rounds: 2" in text
    assert "- Version: 0.9.0" in text
    assert "A: yes" in text
    assert "B: no" in text


def test_report_markdown_notes_missing_context():
    report = build_report("D", ["A", "B"], "", 1, [], "0.9.0")
    assert "- Context: none given" in report.to_markdown()


def test_write_markdown_report_creates_parent_and_file(tmp_path):
    report = build_report("D", ["A", "B"], "", 1, ["A: yes"], "0.9.0")
    path = write_markdown_report(report, tmp_path / "reports" / "debate.md")
    assert path.exists()
    assert "# Decision: D" in path.read_text(encoding="utf-8")


def test_write_markdown_report_replaces_existing_file(tmp_path):
    report = build_report("new", ["A", "B"], "", 1, [], "0.9.0")
    path = tmp_path / "debate.md"
    path.write_text("old", encoding="utf-8")
    write_markdown_report(report, path)
    assert "# Decision: new" in path.read_text(encoding="utf-8")


def test_report_is_json_serializable(tmp_path):
    report = build_report("D", ["A", "B"], "context", 2, ["A: yes"], "0.6.0")
    payload = json.loads(report.to_json())
    assert payload["decision"] == "D"
    assert payload["options"] == ["A", "B"]
    assert payload["rounds"] == 2
    assert payload["transcript"] == ["A: yes"]


def test_write_report_creates_parent_and_file(tmp_path):
    report = build_report("D", ["A", "B"], "", 1, ["A: yes"], "0.6.0")
    path = write_report(report, tmp_path / "reports" / "debate.json")
    assert path.exists()
    assert json.loads(path.read_text(encoding="utf-8"))["version"] == "0.6.0"


def test_write_report_replaces_existing_file(tmp_path):
    report = build_report("new", ["A", "B"], "", 1, [], "0.6.0")
    path = tmp_path / "debate.json"
    path.write_text("old", encoding="utf-8")
    write_report(report, path)
    assert json.loads(path.read_text(encoding="utf-8"))["decision"] == "new"


def test_report_markdown_separates_transcript_lines():
    # Without a blank line between entries, Markdown renders the
    # transcript as one run-on paragraph instead of distinct turns.
    report = build_report("D", ["A", "B"], "", 1, ["A: yes", "B: no"], "0.9.0")
    assert "A: yes\n\nB: no" in report.to_markdown()


def test_report_markdown_lists_options_with_commas():
    # A comma joined line would read as extra options when an option
    # itself contains a comma, so each option gets its own bullet.
    report = build_report("D", ["Stay, then apply", "Leave now"], "", 1, [], "0.10.0")
    text = report.to_markdown()
    assert "  - Stay, then apply" in text
    assert "  - Leave now" in text


def test_report_round_trips_through_json():
    report = build_report("D", ["A", "B"], "context", 2, ["A: yes"], "0.10.0")
    loaded = DebateReport.from_json(report.to_json())
    assert loaded == report


def test_report_from_dict_names_missing_fields():
    with pytest.raises(ValueError, match="missing fields: rounds"):
        DebateReport.from_dict({"decision": "D", "options": ["A", "B"],
                                "user_context": "", "transcript": [],
                                "created_at": "now", "version": "0.10.0"})


def test_report_markdown_counts_turns():
    report = build_report("D", ["A", "B"], "", 1, ["A: yes", "B: no"], "0.10.0")
    assert "- Turns: 2" in report.to_markdown()


def test_report_markdown_notes_empty_transcript():
    report = build_report("D", ["A", "B"], "", 1, [], "0.10.0")
    text = report.to_markdown()
    assert "- Turns: 0" in text
    assert "No debate turns were recorded." in text


def test_transcript_stats_in_report():
    from decision_simulator.report import build_report
    report = build_report("A or B", ["A", "B"], "", 1,
                          ["Future You: A: one two three"], "0.11.0")
    assert report.word_count == 6
    assert report.to_dict()["word_count"] == 6
    assert "Words: 6" in report.to_markdown()
