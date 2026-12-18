from __future__ import annotations

import html
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class DebateReport:
    """Serializable record of one completed decision simulation."""

    decision: str
    options: list[str]
    user_context: str
    rounds: int
    transcript: list[str]
    created_at: str
    version: str

    @property
    def word_count(self) -> int:
        return sum(len(line.split()) for line in self.transcript)

    @property
    def reading_minutes(self) -> float:
        """Rough reading time at 200 words per minute."""
        return round(self.word_count / 200, 1)

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["word_count"] = self.word_count
        data["reading_minutes"] = self.reading_minutes
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "DebateReport":
        fields = {"decision", "options", "user_context", "rounds",
                  "transcript", "created_at", "version"}
        missing = fields - data.keys()
        if missing:
            raise ValueError(f"Report is missing fields: {', '.join(sorted(missing))}.")
        return cls(
            decision=str(data["decision"]),
            options=[str(option) for option in data["options"]],  # type: ignore[union-attr]
            user_context=str(data["user_context"]),
            rounds=int(data["rounds"]),  # type: ignore[arg-type]
            transcript=[str(line) for line in data["transcript"]],  # type: ignore[union-attr]
            created_at=str(data["created_at"]),
            version=str(data["version"]),
        )

    @classmethod
    def from_json(cls, text: str) -> "DebateReport":
        return cls.from_dict(json.loads(text))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n"

    def to_html(self) -> str:
        """Render a self-contained HTML report with all text escaped."""
        options = "".join(f"<li>{html.escape(o)}</li>" for o in self.options)
        turns = "".join(f"<p>{html.escape(line)}</p>" for line in self.transcript)
        return (
            "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(self.decision)}</title></head><body>"
            f"<h1>Decision: {html.escape(self.decision)}</h1>"
            f"<ul>{options}</ul>"
            f"<p>Context: {html.escape(self.user_context or 'none given')}</p>"
            f"<p>Rounds: {self.rounds} | Turns: {len(self.transcript)} | "
            f"Created: {html.escape(self.created_at)} | Version: {html.escape(self.version)}</p>"
            f"<h2>Debate</h2>{turns or '<p>No debate turns were recorded.</p>'}"
            "</body></html>\n"
        )

    def to_markdown(self) -> str:
        """Render the report as a readable Markdown document."""
        lines = [
            f"# Decision: {self.decision}",
            "",
            "- Options:",
            *[f"  - {option}" for option in self.options],
            f"- Context: {self.user_context or 'none given'}",
            f"- Rounds: {self.rounds}",
            f"- Turns: {len(self.transcript)}",
            f"- Words: {self.word_count} (about {self.reading_minutes} min to read)",
            f"- Created: {self.created_at}",
            f"- Version: {self.version}",
            "",
            "## Debate",
            "",
        ]
        if not self.transcript:
            lines.append("No debate turns were recorded.")
        for index, line in enumerate(self.transcript):
            if index:
                lines.append("")
            lines.append(line)
        lines.append("")
        return "\n".join(lines)


def build_report(
    decision: str,
    options: list[str],
    user_context: str,
    rounds: int,
    transcript: list[str],
    version: str,
) -> DebateReport:
    return DebateReport(
        decision=decision,
        options=list(options),
        user_context=user_context,
        rounds=rounds,
        transcript=list(transcript),
        created_at=datetime.now(timezone.utc).isoformat(),
        version=version,
    )


def _atomic_write(destination: Path, text: str) -> Path:
    """Write text to a path atomically, leaving no partial file behind."""
    destination.parent.mkdir(parents=True, exist_ok=True)

    fd, temp_name = tempfile.mkstemp(
        prefix=f".{destination.name}.",
        suffix=".tmp",
        dir=destination.parent,
        text=True,
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, destination)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise
    return destination


def write_report(report: DebateReport, path: str | Path) -> Path:
    """Atomically write a UTF-8 JSON report to a local path."""
    return _atomic_write(Path(path), report.to_json())


def write_markdown_report(report: DebateReport, path: str | Path) -> Path:
    """Atomically write a UTF-8 Markdown report to a local path."""
    return _atomic_write(Path(path), report.to_markdown())


def write_html_report(report: DebateReport, path: str | Path) -> Path:
    """Atomically write a UTF-8 HTML report to a local path."""
    return _atomic_write(Path(path), report.to_html())


def load_report(path: str | Path) -> DebateReport:
    """Load one saved JSON report from disk."""
    return DebateReport.from_json(Path(path).read_text(encoding="utf-8"))


def list_reports(directory: str | Path) -> list[tuple[Path, DebateReport]]:
    """List readable JSON reports in a folder, newest first, skipping corrupt files."""
    folder = Path(directory)
    if not folder.is_dir():
        raise ValueError(f"Reports folder does not exist: {folder}")
    found: list[tuple[Path, DebateReport]] = []
    for path in sorted(folder.glob("*.json")):
        try:
            found.append((path, load_report(path)))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sorted(found, key=lambda item: item[1].created_at, reverse=True)


def compare_reports(left: DebateReport, right: DebateReport) -> str:
    """Render a plain side by side summary of two saved reports."""
    def row(label: str, a: object, b: object) -> str:
        return f"{label}: {a} | {b}"

    lines = [
        row("Decision", left.decision, right.decision),
        row("Options", ", ".join(left.options), ", ".join(right.options)),
        row("Rounds", left.rounds, right.rounds),
        row("Turns", len(left.transcript), len(right.transcript)),
        row("Created", left.created_at, right.created_at),
        row("Version", left.version, right.version),
    ]
    shared = set(left.options) & set(right.options)
    lines.append(f"Shared options: {', '.join(sorted(shared)) or 'none'}")
    return "\n".join(lines) + "\n"
