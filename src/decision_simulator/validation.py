from __future__ import annotations

MAX_OPTIONS = 8

def _clean(value: str) -> str:
    return " ".join(value.split())


def validate_decision(decision: str) -> str:
    value = _clean(decision)
    if not value:
        raise ValueError("Decision cannot be empty.")
    return value

def validate_options(options: list[str]) -> list[str]:
    cleaned = [_clean(option) for option in options]
    if len(cleaned) < 2:
        raise ValueError("Need at least two options to stage a debate.")
    if len(cleaned) > MAX_OPTIONS:
        raise ValueError(f"Need at most {MAX_OPTIONS} options to stage a debate.")
    if any(not option for option in cleaned):
        raise ValueError("Options cannot be empty.")
    if len({option.casefold() for option in cleaned}) != len(cleaned):
        raise ValueError("Options must be distinct.")
    return cleaned


def clean_context(context: str) -> str:
    """Collapse pasted context to one clean line, empty stays empty."""
    return _clean(context)
