from __future__ import annotations

import os
from pathlib import Path


def _parse_dotenv_line(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    if stripped.startswith("export "):
        stripped = stripped[7:].strip()
    if "=" not in stripped:
        return None
    key, _, raw_value = stripped.partition("=")
    key = key.strip()
    if not key or not key.replace("_", "").isalnum():
        return None
    value = raw_value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return key, value


def load_dotenv_file(path: Path) -> int:
    if not path.is_file():
        return 0
    loaded = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        parsed = _parse_dotenv_line(line)
        if not parsed:
            continue
        key, value = parsed
        if key not in os.environ:
            os.environ[key] = value
            loaded += 1
    return loaded


def skill_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_dotenv_candidates() -> list[Path]:
    root = skill_root()
    candidates = [
        root / ".env",
        root.parents[3] / ".env" if len(root.parents) > 3 else None,
    ]
    cwd = Path.cwd().resolve()
    for parent in [cwd, *cwd.parents[:6]]:
        candidates.append(parent / ".env")
    seen: set[Path] = set()
    ordered: list[Path] = []
    for item in candidates:
        if item is None:
            continue
        resolved = item.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        ordered.append(resolved)
    return ordered


def load_local_jira_env() -> list[str]:
    """Nạp biến Jira từ .env local; không ghi đè env đã có sẵn."""
    loaded_from: list[str] = []
    for path in default_dotenv_candidates():
        if load_dotenv_file(path):
            loaded_from.append(str(path))
    return loaded_from
