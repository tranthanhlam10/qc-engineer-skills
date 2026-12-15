from __future__ import annotations

import re
from typing import Any

from .common import normalized
from .config import (
    DEFAULT_PRIORITY,
    JIRA_DESCRIPTION_FORMAT,
    PRIORITY_MAP,
    PRIORITY_PREFIXES,
    TEST_METADATA_PREFIXES,
    TEST_TYPE_MAP,
)
from .description_renderer import bullet_section, code_section, render_description, text_section
from .evidence import evidence_description_lines
from .targets import target_description_lines


def parse_title_metadata(value: str) -> dict[str, Any]:
    remaining = value.strip()
    prefixes: list[str] = []
    while True:
        match = re.match(r"^\s*\[([^\]]+)\]\s*", remaining)
        if not match:
            break
        prefixes.append(match.group(1).strip())
        remaining = remaining[match.end():]

    priority = ""
    test_type = ""
    removed: list[str] = []
    preserved: list[str] = []
    for prefix in prefixes:
        key = normalized(prefix)
        if key in PRIORITY_PREFIXES and key in PRIORITY_MAP:
            priority = priority or PRIORITY_MAP[key]
            removed.append(prefix)
        elif key in TEST_METADATA_PREFIXES:
            test_type = test_type or TEST_TYPE_MAP.get(key, "")
            removed.append(prefix)
        else:
            preserved.append(prefix)
    clean_title = " ".join([*(f"[{item}]" for item in preserved), remaining]).strip()
    return {
        "clean_title": clean_title or value.strip(),
        "priority": priority,
        "test_type": test_type,
        "removed_prefixes": removed,
        "preserved_prefixes": preserved,
    }


def map_priority_value(value: str) -> str:
    key = normalized(value)
    if not key:
        return ""
    if key in PRIORITY_MAP:
        return PRIORITY_MAP[key]
    match = re.search(r"\bp([1-5])\b", key)
    if match:
        return {
            "1": "Blocker(P1)",
            "2": "Critical(P2)",
            "3": "Major(P3)",
            "4": "Minor(P4)",
            "5": "Trivial(P5)",
        }[match.group(1)]
    return ""


def resolve_priority(record: dict[str, str], title_metadata: dict[str, Any]) -> tuple[str, str]:
    if record["severity"]:
        return map_priority_value(record["severity"]), "source_field"
    if title_metadata["priority"]:
        return title_metadata["priority"], "testname_prefix"
    return DEFAULT_PRIORITY, "default"


def build_description(
    record: dict[str, str],
    source_row: int,
    source_url: str,
    source_kind: str,
    selection_reason: str,
    label_classification: dict[str, Any],
    resolved_priority: str,
    priority_source: str,
    target_metadata: dict[str, Any],
    evidence_items: list[dict[str, str]],
    diagnostic_items: list[dict[str, Any]],
    description_format: str = JIRA_DESCRIPTION_FORMAT,
) -> str | dict[str, Any]:
    sections: list[dict[str, Any]] = []

    def add_text(heading: str, value: str) -> None:
        section = text_section(heading, value)
        if section:
            sections.append(section)

    def add_bullets(heading: str, values: list[str]) -> None:
        section = bullet_section(heading, values)
        if section:
            sections.append(section)

    def add_code(heading: str, items: list[dict[str, Any]]) -> None:
        section = code_section(heading, items)
        if section:
            sections.append(section)

    if source_kind == "chat":
        add_text("Steps to reproduce", record["steps"])
        add_text("Actual result", record["actual"])
        add_text("Expected result", record["expected"])
        add_text("Preconditions", record["preconditions"])
        add_text("Test data", record["test_data"])
        add_code("Diagnostic data", diagnostic_items)
        if any((record["environment"], record["branch"], record["domain"], record["target_url"])):
            add_bullets("Affected targets", target_description_lines(target_metadata))
        if evidence_items:
            add_bullets("Evidence", evidence_description_lines(evidence_items))
        add_text("Notes", record["remarks"])
        return render_description(sections, description_format)

    add_text("Preconditions", record["preconditions"])
    add_text("Steps to reproduce", record["steps"])
    add_text("Actual result", record["actual"])
    add_text("Expected result", record["expected"])
    add_text("Test data", record["test_data"])
    if evidence_items:
        add_bullets("Evidence", evidence_description_lines(evidence_items))
    return render_description(sections, description_format)
