from __future__ import annotations

from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    tomllib = None  # type: ignore[assignment]

PROFILE_KEYS = {"model", "rounds", "max_tokens", "timeout", "retries", "stance"}


def _parse_value(raw: str) -> object:
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        return raw[1:-1]
    if raw in ("true", "false"):
        return raw == "true"
    try:
        return int(raw)
    except ValueError:
        return float(raw)


def _parse_simple_toml(text: str) -> dict[str, dict[str, object]]:
    """Parse the small profile subset of TOML on Python 3.10."""
    data: dict[str, dict[str, object]] = {}
    current: dict[str, object] | None = None
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            parts = stripped[1:-1].split(".")
            node = data
            for part in parts:
                node = node.setdefault(part.strip(), {})  # type: ignore[assignment]
            current = node  # type: ignore[assignment]
            continue
        if current is None or "=" not in stripped:
            raise ValueError(f"Cannot parse config line: {line}")
        key, _, value = stripped.partition("=")
        current[key.strip()] = _parse_value(value)
    return data


def load_profile(path: str | Path, name: str) -> dict[str, object]:
    """Load one named profile from a TOML config file."""
    text = Path(path).read_text(encoding="utf-8")
    data = tomllib.loads(text) if tomllib else _parse_simple_toml(text)
    profiles = data.get("profile", {})
    if name not in profiles:
        raise ValueError(f"Profile not found in config: {name}")
    profile = dict(profiles[name])
    unknown = set(profile) - PROFILE_KEYS
    if unknown:
        raise ValueError(f"Unknown profile keys: {', '.join(sorted(unknown))}.")
    return profile
