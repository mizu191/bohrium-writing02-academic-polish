#!/usr/bin/env python3
"""Prepare deterministic sentence IDs and protected-token ledgers for polishing."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from validate_polish import AUTO_PATTERNS

SOURCE_FIELDS = ("source_text", "input_text", "draft", "manuscript", "text", "content")
ABBREVIATIONS = {
    "al", "approx", "cf", "dr", "e.g", "eq", "etc", "fig", "figs", "i.e",
    "mr", "ms", "no", "prof", "sec", "st", "table", "vs",
}
CLOSERS = "\"'”’)]}"


def fail(message):
    print(json.dumps({"status": "error", "message": message}, ensure_ascii=False))
    return 2


def dotted_get(data, field):
    current = data
    for part in field.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(field)
        current = current[part]
    if not isinstance(current, str) or not current.strip():
        raise ValueError(f"field {field!r} is not a non-empty string")
    return current


def find_source_fields(value, path=""):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else key
            if key in SOURCE_FIELDS and isinstance(item, str) and item.strip():
                found.append((child, item))
            found.extend(find_source_fields(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(find_source_fields(item, f"{path}[{index}]"))
    return found


def is_nonprose(block):
    stripped = block.strip()
    lines = stripped.splitlines()
    if stripped.startswith(("```", "~~~", "\\begin", "\\[", "$$")):
        return True
    if stripped.startswith("#"):
        return True
    if lines and all(re.match(r"^\s*(?:\||[-+*]\s+|\d+[.)]\s+)", line) for line in lines):
        return True
    if len(lines) > 1 and all(re.match(r"^\s*\\[A-Za-z]+", line) for line in lines):
        return True
    return False


def english_period_is_boundary(text, index):
    if index + 1 < len(text) and text[index + 1] == ".":
        return False
    if index > 0 and text[index - 1] == ".":
        return False
    if index > 0 and index + 1 < len(text) and text[index - 1].isdigit() and text[index + 1].isdigit():
        return False
    prefix = text[:index]
    match = re.search(r"([A-Za-z]+(?:\.[A-Za-z]+)?)$", prefix)
    if match:
        word = match.group(1).lower()
        if word in ABBREVIATIONS or (len(word) == 1 and word.isalpha()):
            return False
    return True


def split_sentences(block):
    if is_nonprose(block):
        return [block.strip()]

    boundaries = []
    length = len(block)
    for index, char in enumerate(block):
        is_cjk_stop = char in "。！？"
        is_english_stop = char in ".?!" and english_period_is_boundary(block, index)
        if not (is_cjk_stop or is_english_stop):
            continue
        end = index + 1
        while end < length and block[end] in CLOSERS:
            end += 1
        if is_cjk_stop or end >= length or block[end].isspace():
            boundaries.append(end)

    sentences = []
    start = 0
    for end in boundaries:
        sentence = block[start:end].strip()
        if sentence:
            sentences.append(sentence)
        start = end
    tail = block[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences or [block.strip()]


def protected_tokens(text):
    matches = []
    occupied = []
    for kind in ("number_with_unit", "bracket_citation", "cross_reference", "math_fragment"):
        for match in AUTO_PATTERNS[kind].finditer(text):
            matches.append((match.start(), match.end(), match.group(0)))
            occupied.append((match.start(), match.end()))
    for match in AUTO_PATTERNS["numeric_literal"].finditer(text):
        if any(start <= match.start() and match.end() <= end for start, end in occupied):
            continue
        matches.append((match.start(), match.end(), match.group(0)))

    tokens = []
    seen = set()
    for _, _, token in sorted(matches, key=lambda item: (item[0], -(item[1] - item[0]))):
        if token not in seen:
            seen.add(token)
            tokens.append(token)
    return tokens


def build_segments(text):
    normalized = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", normalized)
    result = []
    paragraph = 0
    sentence_counts = {}
    block_counts = {}
    for block in blocks:
        if not block.strip():
            continue
        paragraph += 1
        for unit in split_sentences(block):
            if is_nonprose(block):
                number = block_counts.get(paragraph, 0) + 1
                block_counts[paragraph] = number
                segment_id = f"P{paragraph:04d}-B{number:02d}"
            else:
                number = sentence_counts.get(paragraph, 0) + 1
                sentence_counts[paragraph] = number
                segment_id = f"P{paragraph:04d}-S{number:02d}"
            result.append({
                "segment_id": segment_id,
                "original": unit,
                "protected_tokens": protected_tokens(unit),
            })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--case", help="Path to case.json")
    group.add_argument("--source", help="Path to a UTF-8 text source file")
    parser.add_argument("--field", help="Dotted JSON field containing source text; auto-detect when omitted")
    parser.add_argument("--out", required=True, help="Output segment-ledger JSON path")
    args = parser.parse_args()

    case_id = "unknown"
    if args.source:
        source_path = Path(args.source)
        try:
            raw = source_path.read_bytes()
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeError) as exc:
            return fail(f"cannot read UTF-8 source {source_path}: {exc}")
        source_label = str(source_path)
        case_id = source_path.stem
    else:
        case_path = Path(args.case)
        try:
            case = json.loads(case_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            return fail(f"cannot read case JSON {case_path}: {exc}")
        case_id = case.get("case_id", "unknown") if isinstance(case, dict) else "unknown"
        try:
            if args.field:
                text = dotted_get(case, args.field)
                field = args.field
            else:
                candidates = find_source_fields(case)
                if len(candidates) != 1:
                    paths = [path for path, _ in candidates]
                    return fail(f"source field is ambiguous; use --field. Candidates: {paths}")
                field, text = candidates[0]
        except (KeyError, ValueError) as exc:
            return fail(str(exc))
        source_label = f"{case_path}#{field}"

    if not text.strip():
        return fail("source text is empty")
    segments = build_segments(text)
    if not segments:
        return fail("no source segments were produced")

    payload = {
        "case_id": case_id,
        "source": source_label,
        "source_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "source_chars": len(text),
        "segment_count": len(segments),
        "segments": segments,
        "note": "Review segmentation and supplement scientific proper nouns before editing; unchanged segments omit revised.",
    }
    out_path = Path(args.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        return fail(f"cannot write {out_path}: {exc}")
    print(json.dumps({
        "status": "ok",
        "out": str(out_path),
        "case_id": case_id,
        "segments": len(segments),
        "protected_tokens": sum(len(segment["protected_tokens"]) for segment in segments),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
