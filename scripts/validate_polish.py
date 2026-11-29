#!/usr/bin/env python3
"""Validate academic polishing structure, protected facts, and semantic-risk signals."""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

SCHEMA_VERSION = "academic-language-polish-validation/1.2"
SEGMENT_ID_RE = re.compile(r"^P\d{4}-(?:S|B)\d{2}$")
ALLOWED_STATUS = {"success", "partial", "failed"}
ALLOWED_TYPES = {
    "grammar", "syntax", "punctuation", "terminology", "register",
    "clarity", "cn_en", "structure", "format",
}
PRESERVATION_KEYS = (
    "claim_strength", "scope", "polarity", "causality", "comparison", "agency",
)
PRESERVATION_VALUES = {"unchanged", "not_applicable", "unclear"}
QA_KEYS = (
    "coverage", "terminology", "numbers_units", "citations_figures",
    "modality_scope", "semantic_review", "mechanical_validation",
)
QA_VALUES = {"pass", "warn", "fail", "not_applicable"}

CHANGES_COLUMNS = (
    "segment_id", "edit_type", "original", "revised",
    "reason", "fact_impact", "preservation_note",
)

NUMBER = r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
UNITS = (
    "μm", "μg", "μmol", "μM", "μL", "um", "ug", "umol", "uM", "uL",
    "nm", "mm", "cm", "km", "ng", "mg", "kg", "ms", "min",
    "kHz", "MHz", "GHz", "kPa", "MPa", "GPa", "keV", "MeV", "GeV",
    "mmol", "mol%", "mol", "mM", "mV", "mA", "mL", "eV", "Hz", "Pa",
    "mbar", "bar", "Torr", "ppm", "ppb", "rpm", "wt%", "at%", "vol%",
    "°C", "°F", "K", "V", "A", "L", "h", "s", "m", "g", "M", "%",
)
UNIT_PATTERN = "|".join(re.escape(unit) for unit in sorted(UNITS, key=len, reverse=True))
AUTO_PATTERNS = {
    "number_with_unit": re.compile(r"(?<![A-Za-z0-9_])" + NUMBER + r"\s*(?:" + UNIT_PATTERN + r")(?![A-Za-z])"),
    "numeric_literal": re.compile(r"(?<![A-Za-z0-9_])" + NUMBER),
    "bracket_citation": re.compile(r"\[[0-9,;\-–\s]+\]"),
    "cross_reference": re.compile(
        r"\b(?:Fig(?:ure)?|Table|Eq(?:uation)?|Section|Sec)\.?\s*\d+(?:[A-Za-z]|\.\d+)*"
        r"|(?:图|表|公式)\s*\d+(?:\.\d+)*|第\s*\d+\s*[章节]",
        re.IGNORECASE,
    ),
    "math_fragment": re.compile(r"\$[^$\n]+\$|\\\([^)\n]+\\\)|\\\[[^\]\n]+\\\]"),
}
SEMANTIC_GROUPS = {
    "hedging": {
        "may": ("may",), "might": ("might",), "could": ("could",),
        "suggest": ("suggest", "suggests", "suggested"),
        "indicate": ("indicate", "indicates", "indicated"),
        "possibly": ("possibly",), "likely": ("likely",),
        "appear": ("appear", "appears", "appeared"),
        "seem": ("seem", "seems", "seemed"), "believed": ("believed",),
    },
    "proof_or_absolute": {
        "prove": ("prove", "proves", "proved"),
        "demonstrate": ("demonstrate", "demonstrates", "demonstrated"),
        "confirm": ("confirm", "confirms", "confirmed"),
        "establish": ("establish", "establishes", "established"),
        "verify": ("verify", "verifies", "verified"),
        "always": ("always",), "never": ("never",), "none": ("none",),
    },
    "negation": {
        "not": ("not",), "no": ("no",), "never": ("never",),
        "neither": ("neither",), "without": ("without",), "none": ("none",),
    },
    "causality": {
        "cause": ("cause", "causes", "caused"),
        "lead to": ("lead to", "leads to", "led to"),
        "result in": ("result in", "results in", "resulted in"),
        "associated with": ("associated with",),
        "correlate with": ("correlate with", "correlates with", "correlated with"),
    },
    "quantifier": {
        "all": ("all",), "most": ("most",), "many": ("many",),
        "some": ("some",), "few": ("few",), "every": ("every",), "none": ("none",),
    },
}


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, location, message):
        self.errors.append({"location": location, "message": message})

    def warn(self, location, message):
        self.warnings.append({"location": location, "message": message})


def is_nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def require_object_fields(report, obj, fields, location):
    if not isinstance(obj, dict):
        report.error(location, "must be an object")
        return False
    for field in fields:
        if field not in obj:
            report.error(location, f"missing required field: {field}")
    return True


def normalize_space(value):
    return " ".join(value.split())


def pattern_counter(pattern, text):
    return Counter(match.group(0) for match in pattern.finditer(text))


def compare_automatic_tokens(report, location, original, revised):
    for kind, pattern in AUTO_PATTERNS.items():
        before = pattern_counter(pattern, original)
        after = pattern_counter(pattern, revised)
        if before == after:
            continue
        for token in sorted(before.keys() | after.keys()):
            if before[token] != after[token]:
                report.error(
                    location,
                    f"automatic {kind} changed for {token!r}: {before[token]} -> {after[token]}",
                )


def term_counter(term_groups, text):
    counts = Counter()
    for canonical, variants in term_groups.items():
        for variant in variants:
            pattern = re.compile(r"(?<![A-Za-z])" + re.escape(variant) + r"(?![A-Za-z])", re.IGNORECASE)
            counts[canonical] += len(pattern.findall(text))
    return counts


def semantic_risk_warnings(report, location, original, revised):
    for group, terms in SEMANTIC_GROUPS.items():
        before = term_counter(terms, original)
        after = term_counter(terms, revised)
        changes = [
            f"{term}: {before[term]} -> {after[term]}"
            for term in terms if before[term] != after[term]
        ]
        if changes:
            report.warn(
                location,
                f"semantic-risk group {group} changed ({'; '.join(changes)}); verify preservation or query the author",
            )


def validate_result(data):
    report = Report()
    if not isinstance(data, dict):
        report.error("$", "top level must be a JSON object")
        return report, {}

    top_fields = (
        "case_id", "status", "input", "target_deliverable", "main_result",
        "fact_source_mapping", "author_queries", "qa", "version_boundary",
        "uncertainty", "change_records",
    )
    require_object_fields(report, data, top_fields, "$")

    if not is_nonempty_text(data.get("case_id")):
        report.error("case_id", "must be a non-empty string")
    status = data.get("status")
    if status not in ALLOWED_STATUS:
        report.error("status", "must be success, partial, or failed")

    for field in ("fact_source_mapping", "author_queries", "uncertainty", "change_records"):
        if not isinstance(data.get(field), list):
            report.error(field, "must be an array")

    boundary = data.get("version_boundary")
    require_object_fields(
        report, boundary,
        ("diff_path", "manual_confirmation", "material_gaps", "exceptions",
         "unconfirmed_parts", "completed_segment_ids", "remaining_segment_ids"),
        "version_boundary",
    )
    if isinstance(boundary, dict):
        for field in ("manual_confirmation", "material_gaps", "exceptions",
                      "unconfirmed_parts", "completed_segment_ids", "remaining_segment_ids"):
            if not isinstance(boundary.get(field), list):
                report.error(f"version_boundary.{field}", "must be an array")

    if status == "failed":
        exceptions = boundary.get("exceptions") if isinstance(boundary, dict) else None
        if not exceptions:
            report.error("version_boundary.exceptions", "failed result must explain the failure")
        return report, {"segments": 0, "changed_segments": 0, "change_logs": 0}

    target = data.get("target_deliverable")
    require_object_fields(
        report, target, ("revised_text", "revised_text_path", "format"),
        "target_deliverable",
    )
    revised_text = target.get("revised_text") if isinstance(target, dict) else None
    if not is_nonempty_text(revised_text):
        report.error("target_deliverable.revised_text", "complete revised text must be embedded")
    if isinstance(target, dict) and not is_nonempty_text(target.get("revised_text_path")):
        report.error("target_deliverable.revised_text_path", "must be a non-empty path")

    main = data.get("main_result")
    require_object_fields(
        report, main,
        ("segments", "sentence_edits", "sentence_edit_count", "changes_path",
         "terminology_table_path", "terminology_changes"),
        "main_result",
    )
    if not isinstance(main, dict):
        return report, {}

    segments = main.get("segments")
    logs = main.get("sentence_edits")
    if not isinstance(segments, list) or not segments:
        report.error("main_result.segments", "must be a non-empty array")
        return report, {}
    if not isinstance(logs, list):
        report.error("main_result.sentence_edits", "must be an array")
        logs = []

    by_id = {}
    changed_ids = set()
    unclear_ids = set()
    ordered_revised = []

    for index, segment in enumerate(segments):
        location = f"main_result.segments[{index}]"
        if not isinstance(segment, dict):
            report.error(location, "must be an object")
            continue
        segment_id = segment.get("segment_id")
        if not isinstance(segment_id, str) or not SEGMENT_ID_RE.fullmatch(segment_id):
            report.error(location + ".segment_id", "expected P0001-S01 or P0001-B01 form")
            continue
        if segment_id in by_id:
            report.error(location + ".segment_id", f"duplicate segment ID: {segment_id}")
            continue
        by_id[segment_id] = segment

        original = segment.get("original")
        if not is_nonempty_text(original):
            report.error(location + ".original", "source text must be non-empty")
            continue
        # Unchanged segments may omit `revised`; omission means exact preservation.
        # An explicitly empty revision remains reserved for authorized omission.
        revised = segment.get("revised", original)
        if not isinstance(revised, str):
            report.error(location + ".revised", "must be a string when supplied")
            continue
        if "revised" in segment and not revised and segment.get("omission_authorized") is not True:
            report.error(location + ".revised", "empty revision requires omission_authorized=true")

        compare_automatic_tokens(report, location, original, revised)

        tokens = segment.get("protected_tokens")
        if not isinstance(tokens, list) or any(not is_nonempty_text(t) for t in tokens):
            report.error(location + ".protected_tokens", "must be an array of non-empty strings")
            tokens = []
        for token in tokens:
            original_count = original.count(token)
            revised_count = revised.count(token)
            if original_count == 0:
                report.error(location + ".protected_tokens", f"token absent from original: {token!r}")
            elif original_count != revised_count:
                report.error(
                    location + ".protected_tokens",
                    f"declared token count changed for {token!r}: {original_count} -> {revised_count}",
                )

        changed = original != revised
        if changed:
            changed_ids.add(segment_id)
            semantic_risk_warnings(report, location, original, revised)
            preservation = segment.get("preservation")
            require_object_fields(report, preservation, PRESERVATION_KEYS, location + ".preservation")
            if isinstance(preservation, dict):
                for key in PRESERVATION_KEYS:
                    value = preservation.get(key)
                    if value not in PRESERVATION_VALUES:
                        report.error(location + f".preservation.{key}", "invalid preservation status")
                    if value == "unclear":
                        unclear_ids.add(segment_id)
        ordered_revised.append((segment_id, revised))

    if is_nonempty_text(revised_text):
        normalized_target = normalize_space(revised_text)
        cursor = 0
        for segment_id, revised in ordered_revised:
            needle = normalize_space(revised)
            if not needle:
                continue
            position = normalized_target.find(needle, cursor)
            if position < 0:
                report.error(
                    "target_deliverable.revised_text",
                    f"revised segment {segment_id} is missing or out of source order",
                )
            else:
                cursor = position + len(needle)

    log_ids = set()
    for index, entry in enumerate(logs):
        location = f"main_result.sentence_edits[{index}]"
        require_object_fields(
            report, entry, ("segment_id", "edit_type", "reason", "fact_impact"), location,
        )
        if not isinstance(entry, dict):
            continue
        segment_id = entry.get("segment_id")
        if segment_id not in by_id:
            report.error(location + ".segment_id", "log does not reference a declared segment")
            continue
        if segment_id in log_ids:
            report.error(location + ".segment_id", f"duplicate change log: {segment_id}")
        log_ids.add(segment_id)
        segment = by_id[segment_id]

        edit_types = entry.get("edit_type")
        if (not isinstance(edit_types, list) or not edit_types
                or any(t not in ALLOWED_TYPES for t in edit_types)):
            report.error(location + ".edit_type", "must be non-empty and use allowed change labels")
        if not is_nonempty_text(entry.get("reason")):
            report.error(location + ".reason", "must give a concrete reason")
        fact_impact = entry.get("fact_impact")
        if fact_impact not in {"none", "check", "changed"}:
            report.error(location + ".fact_impact", "must be none, check, or changed")
        if fact_impact == "changed":
            records_text = json.dumps(data.get("change_records"), ensure_ascii=False)
            if segment_id not in records_text:
                report.error(location, "fact_impact=changed requires a matching change_records ID")
        if fact_impact == "check":
            queries_text = json.dumps(data.get("author_queries"), ensure_ascii=False)
            if segment_id not in queries_text:
                report.warn(location, "fact_impact=check should also appear in author_queries")

        original = segment.get("original", "")
        revised = segment.get("revised", "")
        similarity = SequenceMatcher(None, original, revised).ratio()
        needs_note = (
            isinstance(edit_types, list)
            and ({"structure", "cn_en"} & set(edit_types) or similarity < 0.55)
        )
        if needs_note and not is_nonempty_text(entry.get("preservation_note")):
            report.error(location + ".preservation_note", "required for structural/CN-EN or substantial edits")
        if similarity < 0.35:
            report.warn(location, "low source/revision similarity; verify that this remains a minimal edit")

    missing_logs = sorted(changed_ids - log_ids)
    extra_logs = sorted(log_ids - changed_ids)
    if missing_logs:
        report.error("main_result.sentence_edits", f"changed segments without logs: {missing_logs}")
    if extra_logs:
        report.error("main_result.sentence_edits", f"logs for unchanged segments: {extra_logs}")
    if main.get("sentence_edit_count") != len(logs):
        report.error("main_result.sentence_edit_count", "must equal sentence_edits length")

    queries_text = json.dumps(data.get("author_queries"), ensure_ascii=False)
    for segment_id in sorted(unclear_ids):
        if segment_id not in queries_text:
            report.error("author_queries", f"unclear preservation needs a query for {segment_id}")

    qa = data.get("qa")
    require_object_fields(report, qa, QA_KEYS, "qa")
    if isinstance(qa, dict):
        for key in QA_KEYS:
            item = qa.get(key)
            if not isinstance(item, dict):
                report.error(f"qa.{key}", "must be an object with status and evidence")
                continue
            if item.get("status") not in QA_VALUES:
                report.error(f"qa.{key}.status", "invalid QA status")
            if not is_nonempty_text(item.get("evidence")):
                report.error(f"qa.{key}.evidence", "must provide concrete evidence")
            if status == "success" and item.get("status") == "fail":
                report.error(f"qa.{key}.status", "successful result cannot contain failed QA")
            if item.get("status") == "warn":
                report.warn(f"qa.{key}", "QA warning requires explicit resolution or boundary note")

    if isinstance(boundary, dict):
        remaining = boundary.get("remaining_segment_ids")
        if status == "success" and remaining:
            report.error("version_boundary.remaining_segment_ids", "successful result cannot leave segments unprocessed")
        if status == "partial" and not any((
            remaining, boundary.get("unconfirmed_parts"), boundary.get("exceptions"),
        )):
            report.warn("version_boundary", "partial result should identify remaining or unconfirmed scope")

    counts = {
        "segments": len(segments),
        "unique_segment_ids": len(by_id),
        "changed_segments": len(changed_ids),
        "change_logs": len(logs),
        "protected_tokens": sum(len(s.get("protected_tokens", [])) for s in segments if isinstance(s, dict)),
    }
    return report, counts


def validate_changes_ledger(data, report, result_path):
    """Verify changes.csv against segments and sentence_edits, three-way."""
    main = data.get("main_result")
    if not isinstance(main, dict):
        return None
    changes_path = main.get("changes_path")
    if not is_nonempty_text(changes_path):
        report.error("main_result.changes_path", "must reference an existing changes.csv ledger")
        return None
    resolved = Path(changes_path)
    if not resolved.is_absolute():
        resolved = Path(result_path).parent / resolved
    try:
        text = resolved.read_text(encoding="utf-8-sig")
    except OSError as exc:
        report.error("main_result.changes_path", f"cannot read ledger {resolved}: {exc}")
        return None

    segments = main.get("segments")
    logs = main.get("sentence_edits")
    if not isinstance(segments, list):
        segments = []
    if not isinstance(logs, list):
        logs = []

    by_id = {}
    for index, segment in enumerate(segments):
        if not isinstance(segment, dict):
            continue
        segment_id = segment.get("segment_id")
        if isinstance(segment_id, str):
            by_id[segment_id] = segment

    log_by_id = {}
    for entry in logs:
        if isinstance(entry, dict) and isinstance(entry.get("segment_id"), str):
            log_by_id[entry["segment_id"]] = entry

    try:
        reader = csv.reader(text.splitlines())
        rows = list(reader)
    except csv.Error as exc:
        report.error("main_result.changes_path", f"cannot parse ledger: {exc}")
        return None
    if not rows:
        report.error("main_result.changes_path", "ledger is empty")
        return 0
    if rows[0] != list(CHANGES_COLUMNS):
        report.error(
            "main_result.changes_path",
            f"header must be {','.join(CHANGES_COLUMNS)}, got {','.join(rows[0])}",
        )
        return 0

    seen = set()
    for index, row in enumerate(rows[1:], start=2):
        location = f"main_result.changes_path row {index}"
        if len(row) != len(CHANGES_COLUMNS):
            report.error(location, f"expected {len(CHANGES_COLUMNS)} columns, got {len(row)}")
            continue
        segment_id, edit_type, original, revised, reason, fact_impact, preservation_note = row
        segment = by_id.get(segment_id)
        if segment is None:
            report.error(location, f"segment_id {segment_id!r} is not declared")
            continue
        if segment_id in seen:
            report.error(location, f"duplicate ledger row for {segment_id}")
        seen.add(segment_id)
        if segment.get("original") != original or segment.get("revised", segment.get("original")) != revised:
            report.error(location, f"before/after for {segment_id} must match its segment")
        if segment.get("original") == revised:
            report.error(location, f"ledger row for unchanged segment {segment_id}")

        log = log_by_id.get(segment_id)
        if log is None:
            report.error(location, f"no change log for {segment_id}")
            continue
        expected_types = ";".join(log.get("edit_type", []))
        if edit_type != expected_types:
            report.error(location, f"edit_type {edit_type!r} does not match log {expected_types!r}")
        if reason != log.get("reason"):
            report.error(location, "reason does not match sentence_edits")
        if fact_impact != log.get("fact_impact"):
            report.error(location, "fact_impact does not match sentence_edits")
        if preservation_note != log.get("preservation_note", ""):
            report.error(location, "preservation_note does not match sentence_edits")

    changed_ids = {
        segment_id for segment_id, segment in by_id.items()
        if segment.get("original") != segment.get("revised", segment.get("original"))
    }
    missing_rows = sorted(changed_ids - seen)
    extra_rows = sorted(seen - changed_ids)
    if missing_rows:
        report.error("main_result.changes_path", f"missing ledger rows: {missing_rows}")
    if extra_rows:
        report.error("main_result.changes_path", f"ledger rows for unchanged segments: {extra_rows}")
    if len(seen) != len(logs):
        report.error("main_result.changes_path", "ledger row count must equal sentence_edits length")
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_json", help="Path to result.json or a default-schema edit audit")
    parser.add_argument("--report", help="Write full validation report to this JSON path")
    parser.add_argument("--strict", action="store_true", help="Treat semantic/QA warnings as failures")
    args = parser.parse_args()

    result_path = Path(args.result_json)
    try:
        raw = result_path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "status": "error",
            "errors": [{"location": "$", "message": str(exc)}],
            "warnings": [],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2

    report, counts = validate_result(data)
    if data.get("status") != "failed":
        ledger_rows = validate_changes_ledger(data, report, result_path)
        if ledger_rows is not None:
            counts["changes_rows"] = ledger_rows
    failed = bool(report.errors) or (args.strict and bool(report.warnings))
    payload = {
        "schema_version": SCHEMA_VERSION,
        "status": "fail" if failed else "pass",
        "result_sha256": hashlib.sha256(raw).hexdigest(),
        "counts": counts,
        "errors": report.errors,
        "warnings": report.warnings,
        "note": "Automatic checks detect structural/factual drift and semantic risk; scientific meaning still requires review.",
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        report_path = Path(args.report)
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(text, encoding="utf-8")
        except OSError as exc:
            print(json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False))
            return 2
    print(text, end="")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
