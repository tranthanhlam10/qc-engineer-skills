from __future__ import annotations

import re
from typing import Any

from .common import contains_marker, normalized
from .config import QUALITY, SUMMARY


MAX_SUMMARY_LENGTH = int(SUMMARY["max_length"])
GENERIC_OPENERS = list(SUMMARY["generic_openers"])
TECHNICAL_TERMS = dict(SUMMARY["technical_terms"])
TEST_CONTEXT_PREFIX = str(SUMMARY["test_context_prefix"])
PENDING_SYMPTOM_SUFFIX = str(SUMMARY["pending_symptom_suffix"])
NOT_RUN_MARKERS = list(QUALITY["not_run_markers"])
SYMPTOMLESS_MARKERS = list(QUALITY["symptomless_actual_markers"])
NEGATION_MARKERS = list(QUALITY["negation_markers"])
VAGUE_ACTUALS = set(QUALITY["vague_actuals"])
TEST_INTENT_PATTERN = re.compile(
    r"^(?:kiểm\s+tra|kiem\s+tra|verify|validate|test)\s+",
    flags=re.IGNORECASE,
)
CODE_SPAN_PATTERN = re.compile(r"`[^`]*`")
QUESTION_PATTERN = re.compile(r"\?(?:\s|$)")
SENTENCE_BREAK_PATTERN = re.compile(r"[.;]\s+")


def _compact(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" \t\n.,;:-")


def _sentence_case(value: str) -> str:
    return value[:1].upper() + value[1:] if value else ""


def _remove_generic_opener(value: str) -> tuple[str, bool]:
    text = _compact(value)
    words = list(re.finditer(r"\S+", text))
    for opener in sorted(GENERIC_OPENERS, key=lambda item: len(normalized(item).split()), reverse=True):
        count = len(normalized(opener).split())
        if count > len(words):
            continue
        boundary = words[count - 1].end()
        if normalized(text[:boundary]) == normalized(opener):
            return text[boundary:].lstrip(" \t,;:-"), True
    return text, False


def _normalize_technical_terms(value: str) -> tuple[str, bool]:
    text = value
    changed = False
    for source, target in TECHNICAL_TERMS.items():
        pattern = rf"(?<![\w]){re.escape(source)}(?![\w])"
        updated = re.sub(pattern, target, text, flags=re.IGNORECASE)
        changed = changed or updated != text
        text = updated
    return text, changed


def _condense_example(value: str) -> tuple[str, bool]:
    pattern = re.compile(
        r"^(?P<context>.+?)[,;]?\s*(?:ví\s+dụ(?:\s+như)?|vi\s+du(?:\s+nhu)?)\s+"
        r"(?P<example>.+?)\s+(?:thì|thi)\s+(?P<result>.+)$",
        flags=re.IGNORECASE,
    )
    match = pattern.match(value)
    if not match:
        return value, False
    context = _compact(match.group("context"))
    example = _compact(match.group("example"))
    result = _compact(match.group("result"))
    if not all((context, example, result)):
        return value, False
    return _compact(f"{result} {context} khi {example}"), True


def _move_outcome_before_trigger(value: str) -> tuple[str, bool]:
    match = re.match(r"^(?:khi)\s+(?P<trigger>.+?)\s+(?:thì)\s+(?P<outcome>.+)$", value, flags=re.IGNORECASE)
    if not match:
        return value, False
    trigger = _compact(match.group("trigger"))
    outcome = _compact(match.group("outcome"))
    if not trigger or not outcome:
        return value, False
    return _compact(f"{outcome} khi {trigger}"), True


def _clean_actual_for_summary(value: str) -> tuple[str, list[str]]:
    transformations: list[str] = []
    text = _compact(value)
    if text != value.strip():
        transformations.append("normalized_whitespace")
    text, removed = _remove_generic_opener(text)
    if removed:
        transformations.append("removed_generic_opener")
    without_error_marker = re.sub(r"^(?:đang\s+)?(?:bị\s+)?(?:bug|lỗi)\s*[:\-]?\s*", "", text, flags=re.IGNORECASE)
    if without_error_marker != text:
        transformations.append("removed_generic_error_marker")
    text = without_error_marker
    text, condensed = _condense_example(text)
    if condensed:
        transformations.append("condensed_example")
    else:
        text, reordered = _move_outcome_before_trigger(text)
        if reordered:
            transformations.append("moved_outcome_before_trigger")
        text = re.sub(r"[,;]?\s*(?:ví\s+dụ(?:\s+như)?|vi\s+du(?:\s+nhu)?)\s+", " ", text, flags=re.IGNORECASE)
    text = _compact(text)
    text, technical_changed = _normalize_technical_terms(text)
    if technical_changed:
        transformations.append("normalized_technical_terms")
    return _sentence_case(text), transformations


def _test_focus(value: str) -> tuple[str, list[str]]:
    transformations: list[str] = []
    text = _compact(value)
    without_metadata = re.sub(r"^(?:\s*\[[^\]]+\]\s*)+", "", text)
    if without_metadata != text:
        transformations.append("removed_test_metadata")
    text = TEST_INTENT_PATTERN.sub("", without_metadata).strip()
    if text != without_metadata:
        transformations.append("removed_test_intent")
    text, technical_changed = _normalize_technical_terms(text)
    if technical_changed:
        transformations.append("normalized_technical_terms")
    return _sentence_case(text), transformations


def _clauses_outside_code(value: str) -> list[str]:
    code_spans = [(match.start(), match.end()) for match in CODE_SPAN_PATTERN.finditer(value)]
    clauses: list[str] = []
    start = 0
    for match in SENTENCE_BREAK_PATTERN.finditer(value):
        if any(span_start <= match.start() < span_end for span_start, span_end in code_spans):
            continue
        clauses.append(value[start : match.start()])
        start = match.end()
    clauses.append(value[start:])
    return [clause for clause in (_compact(item) for item in clauses) if clause]


def _select_defect_clause(value: str) -> tuple[str, bool]:
    """Chọn mệnh đề mô tả lỗi; mệnh đề đầu có thể đang mô tả hành vi đúng."""
    clauses = _clauses_outside_code(value)
    if len(clauses) < 2:
        return clauses[0] if clauses else value, False
    if contains_marker(clauses[0], NEGATION_MARKERS):
        return clauses[0], False
    for clause in clauses[1:]:
        if contains_marker(clause, NEGATION_MARKERS):
            return clause, True
    return clauses[0], False


def _short_actual_symptom(value: str) -> tuple[str, list[str]]:
    transformations: list[str] = []
    text = _compact(value)
    without_rerun = re.sub(r"^rerun\b[^:]{0,80}:\s*", "", text, flags=re.IGNORECASE)
    if without_rerun != text:
        transformations.append("removed_rerun_context")
    text = without_rerun
    contrast_parts = re.split(r"\b(?:nhưng|tuy\s+nhiên|however)\b", text, flags=re.IGNORECASE)
    if len(contrast_parts) > 1:
        text = contrast_parts[-1].strip(" \t,;:-")
        transformations.append("selected_contrast_clause")
    text, selected_defect = _select_defect_clause(text)
    if selected_defect:
        transformations.append("selected_defect_clause")
    text, cleaned_transformations = _clean_actual_for_summary(text)
    transformations.extend(cleaned_transformations)
    shortened = re.split(r"\s+khi\s+", text, maxsplit=1, flags=re.IGNORECASE)[0]
    shortened = _compact(shortened)
    if shortened != text:
        transformations.append("shortened_actual_symptom")
    return shortened, transformations


def _symptom_from_actual(value: str) -> tuple[str, list[str], str]:
    """Trả về (triệu chứng, transformations, issue); issue rỗng khi Actual mô tả được lỗi."""
    text = _compact(value)
    if not text:
        return "", [], "no_observable_symptom"
    if contains_marker(text, NOT_RUN_MARKERS):
        return "", [], "not_run"
    if QUESTION_PATTERN.search(text):
        return "", [], "question"
    if contains_marker(text, SYMPTOMLESS_MARKERS):
        return "", [], "review_note"
    symptom, transformations = _short_actual_symptom(text)
    symptom_key = normalized(symptom)
    if not symptom_key or symptom_key in VAGUE_ACTUALS:
        return "", transformations, "no_observable_symptom"
    return symptom, transformations, ""


def _truncate(value: str, transformations: list[str]) -> str:
    text = _compact(value)
    if len(text) <= MAX_SUMMARY_LENGTH:
        return text
    transformations.append("truncated_to_jira_limit")
    if MAX_SUMMARY_LENGTH <= 3:
        return text[:MAX_SUMMARY_LENGTH]
    return text[: MAX_SUMMARY_LENGTH - 3].rstrip() + "..."


def propose_summary(record: dict[str, str], source_kind: str, title_metadata: dict[str, Any]) -> dict[str, Any]:
    transformations: list[str] = []
    clean_title = title_metadata["clean_title"]
    supplied_summary = record["bug_summary"]
    test_context = ""
    symptom_state = "available"
    symptom_issue = ""

    if source_kind == "chat":
        source = "explicit_bug_summary" if supplied_summary else "chat_testname"
        body = clean_title or record["actual"] or "Hành vi lỗi cần làm rõ"
        body = _compact(body)
    elif supplied_summary and not normalized(supplied_summary).startswith(("kiem tra", "verify", "validate", "test ")):
        source = "explicit_bug_summary"
        body = _compact(clean_title)
        body, technical_changed = _normalize_technical_terms(body)
        if technical_changed:
            transformations.append("normalized_technical_terms")
    else:
        focus, focus_transformations = _test_focus(record["title"] or record["bug_summary"])
        symptom, symptom_transformations, symptom_issue = _symptom_from_actual(record["actual"])
        transformations.extend(focus_transformations)
        transformations.extend(symptom_transformations)
        if symptom:
            source = "actual_symptom_and_testname"
            body = symptom
            test_context = focus
        else:
            symptom_state = "unavailable"
            source = "testname_pending_symptom"
            body = f"{focus} - {PENDING_SYMPTOM_SUFFIX}" if focus else _sentence_case(PENDING_SYMPTOM_SUFFIX)

    component = _compact(record["component"])
    component = re.sub(r"^\[([^\]]+)\]\s*", r"\1 - ", component).strip(" -")
    if source_kind != "chat" and component and not body.startswith("["):
        body = f"[{component}] {body}"
        transformations.append("added_component")

    if test_context:
        with_context = f"{body} - {TEST_CONTEXT_PREFIX} {test_context}"
        if len(with_context) <= MAX_SUMMARY_LENGTH:
            body = with_context
            transformations.append("appended_test_context")
        else:
            transformations.append("dropped_test_context")

    recommended = _truncate(body, transformations)
    return {
        "recommended": recommended,
        "source": source,
        "symptom_state": symptom_state,
        "symptom_issue": symptom_issue,
        "transformations": list(dict.fromkeys(transformations)),
        "review_required": True,
    }
