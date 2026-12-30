#!/usr/bin/env python3
"""Deterministic editorial X-ray for technical Markdown reports.

Standard library only (Python 3.10+). Measures structural and prose signals:
  1. Sentence-length burstiness (CV, alternation index, >30-word outliers)
  2. Metronomic flat stretches (>=3 similar-length sentences) and staccato chains (>=3 <=10w)
  3. Consecutive opener repetition (1-word / 2-word) and bare "This/It" openers
  4. Paragraph length spread (>120w walls) and bullet-to-prose ratio
  5. Heading-only outline scan, generic topic-heading flags, and literal "BLUF" check
  6. High-precision structural and lexical AI-tell counts

Treat every metric as an editorial lens, never as a rigid score target to game.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Abbreviations that should not terminate a sentence.
TITLE_ABBREVS = {"dr", "mr", "mrs", "ms", "prof", "sr", "jr", "st"}
COMMON_ABBREVS = {
    "e.g",
    "i.e",
    "vs",
    "etc",
    "cf",
    "fig",
    "eq",
    "sec",
    "no",
    "al",
    "inc",
    "ltd",
    "co",
    "dept",
    "approx",
    "est",
    "a.m",
    "p.m",
}

GENERIC_HEADINGS = {
    "overview",
    "introduction",
    "intro",
    "background",
    "context",
    "summary",
    "executive summary",
    "analysis",
    "results",
    "discussion",
    "conclusion",
    "conclusions",
    "next steps",
    "recommendations",
    "performance",
    "architecture",
    "details",
    "implementation",
    "testing",
    "metrics",
    "findings",
    "key findings",
    "methodology",
    "proposed solution",
    "solution",
}

BARE_PRONOUN_OPENER_RE = re.compile(
    r"^(?:This|It)\s+(?:is|was|are|were|has|had|can|will|would|could|should|"
    r"may|might|creates?|makes?|allows?|enables?|ensures?|provides?|means?|"
    r"leads?|causes?|results?|prevents?|reduces?|improves?|shows?|demonstrates?)\b"
)

AI_TELL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "binary_contrast_pivot",
        re.compile(
            r"\b(?:isn't|is not|wasn't|was not|aren't|are not)\s+just\b[^.!?]{1,80}\b(?:it's|it is|they're|but)\b"
            r"|\bnot\s+just\b[^.!?]{1,60}\bbut\s+(?:also\s+)?\b"
            r"|\b(?:isn't|is not)\s+[^.!?]{2,50}[—–;.,]\s*it(?:'s| is)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "throat_clearing",
        re.compile(
            r"\b(?:it is worth noting that|it's worth noting that|"
            r"it is important to (?:note|remember) that|"
            r"in today's rapidly evolving|at the end of the day|"
            r"here's why that matters|in conclusion,?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "wordy_connector",
        re.compile(
            r"\b(?:in order to|due to the fact that|with regard to|for the purpose of)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "copula_avoidance",
        re.compile(
            r"\b(?:serves as|stands as|acts as|boasts a|boasts an)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "ai_vocabulary",
        re.compile(
            r"\b(?:delve[sd]?|tapestry|pivotal|underscor(?:e[sd]?|ing)|"
            r"utiliz(?:e[sd]?|ing)|flywheel|north star|paradigm|"
            r"additionally|furthermore|moreover)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "stacked_hedge",
        re.compile(
            r"\b(?:may|might|could)\s+(?:potentially|possibly|perhaps)\b"
            r"|\bpotentially\s+(?:may|might|could)\b",
            re.IGNORECASE,
        ),
    ),
]

LITERAL_BLUF_RE = re.compile(r"\b(?:BLUF|bottom line up front)\b", re.IGNORECASE)
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.*?)\s*#*$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.*)$")
HRULE_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")


@dataclass
class HeadingItem:
    line: int
    level: int
    text: str
    generic: bool


@dataclass
class TextBlock:
    line: int
    kind: str  # "paragraph" or "list_item"
    text: str


@dataclass
class SentenceRecord:
    line: int
    paragraph_index: int
    text: str
    words: int
    first_word: str
    first_two: str


def clean_inline_markdown(text: str) -> str:
    """Strip inline Markdown markup while preserving sentence structure."""
    # Remove inline images ![alt](url)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    # Replace links [label](url) with label
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Replace inline code with single neutral token so paths/dots do not split sentences
    text = re.sub(r"`[^`]+`", "CODE", text)
    # Strip bold/italic markers
    text = re.sub(r"(\*\*|__|\*|_)", "", text)
    # Collapse whitespace
    return re.sub(r"\s+", " ", text).strip()


def extract_markdown_structure(raw_text: str) -> tuple[list[HeadingItem], list[TextBlock]]:
    """Extract headings, prose paragraphs, and list items while skipping code/tables/frontmatter."""
    lines = raw_text.splitlines()
    headings: list[HeadingItem] = []
    blocks: list[TextBlock] = []

    i = 0
    # Skip YAML frontmatter if present at start of file
    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() != "---":
            i += 1
        i += 1

    in_fence = False
    fence_char = ""
    in_html_comment = False
    para_buf: list[str] = []
    para_start_line = 0

    def flush_paragraph() -> None:
        nonlocal para_buf, para_start_line
        if para_buf:
            cleaned = clean_inline_markdown(" ".join(para_buf))
            if cleaned:
                blocks.append(TextBlock(line=para_start_line, kind="paragraph", text=cleaned))
            para_buf = []
            para_start_line = 0

    while i < len(lines):
        line_num = i + 1
        raw_line = lines[i]
        stripped = raw_line.strip()
        i += 1

        # Handle fenced code blocks
        fence_match = re.match(r"^\s*(`{3,}|~{3,})", raw_line)
        if fence_match:
            flush_paragraph()
            marker = fence_match.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_char = marker
            elif marker == fence_char:
                in_fence = False
                fence_char = ""
            continue
        if in_fence:
            continue

        # Handle HTML comments
        if in_html_comment:
            if "-->" in raw_line:
                in_html_comment = False
            continue
        if stripped.startswith("<!--"):
            flush_paragraph()
            if "-->" not in stripped:
                in_html_comment = True
            continue

        # Blank line terminates paragraph
        if not stripped:
            flush_paragraph()
            continue

        # Skip horizontal rules, tables, blockquotes, and standalone images
        if (
            HRULE_RE.match(stripped)
            or stripped.startswith("|")
            or stripped.startswith(">")
            or re.match(r"^!\[[^\]]*\]\([^)]*\)$", stripped)
        ):
            flush_paragraph()
            continue

        # Headings
        h_match = HEADING_RE.match(stripped)
        if h_match:
            flush_paragraph()
            level = len(h_match.group(1))
            h_text = clean_inline_markdown(h_match.group(2))
            normalized = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", h_text).strip().lower()
            normalized = re.sub(r"[:?!.]+$", "", normalized).strip()
            is_generic = level >= 2 and normalized in GENERIC_HEADINGS
            headings.append(HeadingItem(line=line_num, level=level, text=h_text, generic=is_generic))
            continue

        # List items
        list_match = LIST_ITEM_RE.match(raw_line)
        if list_match:
            flush_paragraph()
            item_text = clean_inline_markdown(list_match.group(1))
            if item_text:
                blocks.append(TextBlock(line=line_num, kind="list_item", text=item_text))
            continue

        # Otherwise accumulate narrative paragraph
        if not para_buf:
            para_start_line = line_num
        para_buf.append(stripped)

    flush_paragraph()
    return headings, blocks


def _ends_with_abbreviation(segment: str) -> bool:
    """Return True if segment ends with an abbreviation that should not end a sentence."""
    words = segment.rstrip().split()
    if not words:
        return False
    last = words[-1].lstrip('("\'[{').rstrip('"\')]}')
    if not last.endswith("."):
        return False
    core = last[:-1].lower()
    if core in TITLE_ABBREVS:
        return True
    if core in COMMON_ABBREVS:
        return True
    # Single capital initial (e.g. "M.") or dotted acronym ("U.S.", "U.S.A.")
    if re.fullmatch(r"([A-Za-z]\.)+", last):
        return len(words) <= 3 or len(last) == 2
    return False


def split_sentences(block_text: str) -> list[str]:
    """Split a clean prose block into sentences while preserving abbreviations and decimals."""
    # Protect URLs and decimal/version numbers temporarily
    protected = re.sub(r"(https?://\S+)", lambda m: m.group(1).replace(".", "\x00"), block_text)
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\x00", protected)

    chunks = re.split(r'(?<=[.!?])(?:["\')\]])?\s+', protected.strip())
    merged: list[str] = []
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        if merged and _ends_with_abbreviation(merged[-1]):
            merged[-1] = f"{merged[-1]} {chunk}"
        else:
            merged.append(chunk)

    return [s.replace("\x00", ".") for s in merged if s.strip()]


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def excerpt(text: str, limit: int = 88) -> str:
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def analyze_document(raw_text: str) -> dict[str, Any]:
    """Run all deterministic editorial checks on Markdown text."""
    headings, blocks = extract_markdown_structure(raw_text)
    paragraphs = [b for b in blocks if b.kind == "paragraph"]
    list_items = [b for b in blocks if b.kind == "list_item"]

    prose_words = sum(count_words(p.text) for p in paragraphs)
    list_words = sum(count_words(li.text) for li in list_items)
    total_body_words = prose_words + list_words
    bullet_ratio = round(list_words / total_body_words, 3) if total_body_words else 0.0

    # Sentence extraction over narrative paragraphs
    sentence_records: list[SentenceRecord] = []
    paragraph_summaries: list[dict[str, Any]] = []
    long_paragraphs: list[dict[str, Any]] = []

    flat_stretches: list[dict[str, Any]] = []
    staccato_chains: list[dict[str, Any]] = []
    repeated_openers: list[dict[str, Any]] = []
    bare_pronoun_openers: list[dict[str, Any]] = []

    for p_idx, para in enumerate(paragraphs):
        p_words = count_words(para.text)
        sents = split_sentences(para.text)
        p_records: list[SentenceRecord] = []
        for s in sents:
            tokens = WORD_RE.findall(s)
            if not tokens:
                continue
            rec = SentenceRecord(
                line=para.line,
                paragraph_index=p_idx,
                text=s,
                words=len(tokens),
                first_word=tokens[0].lower(),
                first_two=" ".join(t.lower() for t in tokens[:2]),
            )
            p_records.append(rec)
            sentence_records.append(rec)
            if BARE_PRONOUN_OPENER_RE.match(s):
                bare_pronoun_openers.append({"line": para.line, "sentence": excerpt(s)})

        paragraph_summaries.append(
            {"line": para.line, "words": p_words, "sentences": len(p_records)}
        )
        if p_words > 120:
            long_paragraphs.append(
                {"line": para.line, "words": p_words, "preview": excerpt(para.text)}
            )

        # Within-paragraph rhythm diagnostics
        lengths = [r.words for r in p_records]
        # 1. Staccato chains (>=3 consecutive sentences <=10 words)
        run_start = 0
        while run_start < len(p_records):
            if lengths[run_start] <= 10:
                run_end = run_start
                while run_end < len(p_records) and lengths[run_end] <= 10:
                    run_end += 1
                if run_end - run_start >= 3:
                    staccato_chains.append(
                        {
                            "line": para.line,
                            "count": run_end - run_start,
                            "lengths": lengths[run_start:run_end],
                            "preview": excerpt(" ".join(r.text for r in p_records[run_start:run_end])),
                        }
                    )
                run_start = run_end
            else:
                run_start += 1

        # 2. Flat stretches (>=3 consecutive sentences within <=4 words spread, max > 10)
        idx = 0
        while idx + 2 < len(p_records):
            window = lengths[idx : idx + 3]
            if max(window) > 10 and (max(window) - min(window)) <= 4:
                end = idx + 3
                while end < len(p_records):
                    candidate = lengths[idx : end + 1]
                    if max(candidate) - min(candidate) <= 4:
                        end += 1
                    else:
                        break
                flat_stretches.append(
                    {
                        "line": para.line,
                        "count": end - idx,
                        "lengths": lengths[idx:end],
                        "preview": excerpt(" ".join(r.text for r in p_records[idx:end])),
                    }
                )
                idx = end
            else:
                idx += 1

        # 3. Repeated openers (>=3 consecutive sentences with same first word or 2-word start)
        idx = 0
        while idx + 2 < len(p_records):
            w1 = p_records[idx].first_word
            if p_records[idx + 1].first_word == w1 and p_records[idx + 2].first_word == w1:
                end = idx + 3
                while end < len(p_records) and p_records[end].first_word == w1:
                    end += 1
                same_two = len({r.first_two for r in p_records[idx:end]}) == 1
                repeated_openers.append(
                    {
                        "line": para.line,
                        "opener": p_records[idx].first_two if same_two else w1,
                        "count": end - idx,
                        "preview": excerpt(" ".join(r.text for r in p_records[idx:end])),
                    }
                )
                idx = end
            else:
                idx += 1

    # Global sentence burstiness metrics
    all_lengths = [r.words for r in sentence_records]
    over_30 = [
        {"line": r.line, "words": r.words, "sentence": excerpt(r.text)}
        for r in sentence_records
        if r.words > 30
    ]

    if len(all_lengths) >= 2:
        mean_len = statistics.mean(all_lengths)
        median_len = statistics.median(all_lengths)
        stdev_len = statistics.stdev(all_lengths)
        cv = stdev_len / mean_len if mean_len else 0.0
        diffs = [abs(all_lengths[k] - all_lengths[k - 1]) for k in range(1, len(all_lengths))]
        alt_index = (statistics.mean(diffs) / mean_len) if mean_len else 0.0
    elif len(all_lengths) == 1:
        mean_len = float(all_lengths[0])
        median_len = float(all_lengths[0])
        stdev_len = 0.0
        cv = 0.0
        alt_index = 0.0
    else:
        mean_len = median_len = stdev_len = cv = alt_index = 0.0

    if len(all_lengths) < 5:
        rhythm_label = "insufficient_sample"
    elif cv < 0.25:
        rhythm_label = "uniform"
    elif cv < 0.35:
        rhythm_label = "moderate"
    elif cv <= 0.70:
        rhythm_label = "varied"
    else:
        rhythm_label = "high_spread"

    # AI tells, em-dash density, and literal BLUF checks across all extracted prose + list blocks
    ai_tells: list[dict[str, Any]] = []
    literal_bluf_hits: list[dict[str, Any]] = []
    em_dash_count = 0

    for h in headings:
        if LITERAL_BLUF_RE.search(h.text):
            literal_bluf_hits.append({"line": h.line, "where": "heading", "text": h.text})

    for b in blocks:
        em_dash_count += b.text.count("—")
        if LITERAL_BLUF_RE.search(b.text):
            literal_bluf_hits.append({"line": b.line, "where": b.kind, "text": excerpt(b.text)})
        for label, pat in AI_TELL_PATTERNS:
            for match in pat.finditer(b.text):
                ai_tells.append(
                    {
                        "line": b.line,
                        "pattern": label,
                        "match": match.group(0),
                        "context": excerpt(b.text),
                    }
                )

    em_dash_per_100 = round((em_dash_count / total_body_words) * 100, 2) if total_body_words else 0.0
    para_word_counts = [p["words"] for p in paragraph_summaries]

    return {
        "note": "Editorial X-ray only. Use these signals to guide human judgment; never distort clarity to game a metric.",
        "summary": {
            "prose_words": prose_words,
            "list_words": list_words,
            "total_body_words": total_body_words,
            "bullet_to_prose_ratio": bullet_ratio,
            "bullet_soup_flag": total_body_words >= 250 and bullet_ratio > 0.45,
            "paragraph_count": len(paragraphs),
            "mean_paragraph_words": round(statistics.mean(para_word_counts), 1) if para_word_counts else 0.0,
            "max_paragraph_words": max(para_word_counts) if para_word_counts else 0,
            "em_dash_count": em_dash_count,
            "em_dash_per_100_words": em_dash_per_100,
        },
        "rhythm": {
            "sentence_count": len(all_lengths),
            "mean_words": round(mean_len, 1),
            "median_words": round(median_len, 1),
            "stdev_words": round(stdev_len, 1),
            "cv": round(cv, 3),
            "alternation_index": round(alt_index, 3),
            "min_words": min(all_lengths) if all_lengths else 0,
            "max_words": max(all_lengths) if all_lengths else 0,
            "rhythm_assessment": rhythm_label,
            "over_30_words": over_30,
            "flat_stretches": flat_stretches,
            "staccato_chains": staccato_chains,
        },
        "cohesion": {
            "repeated_openers": repeated_openers,
            "bare_pronoun_openers": bare_pronoun_openers,
            "long_paragraphs": long_paragraphs,
        },
        "headings": {
            "outline": [asdict(h) for h in headings],
            "generic_headings": [asdict(h) for h in headings if h.generic],
        },
        "flags": {
            "literal_bluf": literal_bluf_hits,
            "ai_tells": ai_tells,
        },
    }


def format_markdown(report: dict[str, Any], source_label: str) -> str:
    """Render audit results as a compact, scannable Markdown report."""
    s = report["summary"]
    r = report["rhythm"]
    c = report["cohesion"]
    h = report["headings"]
    f = report["flags"]

    out: list[str] = [
        f"# Prose Audit: `{source_label}`",
        "",
        f"> {report['note']}",
        "",
        "## Overview Metrics",
        "",
        "| Metric | Value | Editorial Signal |",
        "| :--- | :--- | :--- |",
        f"| Body words (prose / list) | {s['total_body_words']} ({s['prose_words']} / {s['list_words']}) | Bullet share: {s['bullet_to_prose_ratio'] * 100:.1f}%{' (possible bullet-soup)' if s['bullet_soup_flag'] else ''} |",
        f"| Narrative paragraphs | {s['paragraph_count']} (avg {s['mean_paragraph_words']}w, max {s['max_paragraph_words']}w) | {len(c['long_paragraphs'])} over 120 words |",
        f"| Sentences (narrative) | {r['sentence_count']} (mean {r['mean_words']}w, median {r['median_words']}w, range {r['min_words']}–{r['max_words']}w) | {len(r['over_30_words'])} over 30 words |",
        f"| Burstiness (CV / Alternation) | {r['cv']} / {r['alternation_index']} | Assessment: `{r['rhythm_assessment']}` (natural analytical prose often lands ~0.35–0.65) |",
        f"| Em-dash density | {s['em_dash_count']} ({s['em_dash_per_100_words']} / 100w) | {'High density — check punctuation variety' if s['em_dash_per_100_words'] > 1.5 else 'Normal'} |",
        "",
        "## Heading-Only Outline Scan",
        "",
    ]

    if h["outline"]:
        for item in h["outline"]:
            indent = "  " * (item["level"] - 1)
            tag = " **[generic label — consider stating a claim]**" if item["generic"] else ""
            out.append(f"{indent}- L{item['line']} `H{item['level']}`: {item['text']}{tag}")
    else:
        out.append("- *(No H1–H4 headings detected)*")

    out.extend(["", "## Rhythm & Cohesion Findings", ""])

    any_finding = False
    if r["flat_stretches"]:
        any_finding = True
        out.append(f"### Flat Cadence Stretches ({len(r['flat_stretches'])})")
        for item in r["flat_stretches"]:
            out.append(f"- **L{item['line']}** ({item['count']} sentences, lengths {item['lengths']}): \"{item['preview']}\"")
        out.append("")

    if r["staccato_chains"]:
        any_finding = True
        out.append(f"### Staccato Short-Sentence Chains ({len(r['staccato_chains'])})")
        for item in r["staccato_chains"]:
            out.append(f"- **L{item['line']}** ({item['count']} sentences <=10w, lengths {item['lengths']}): \"{item['preview']}\"")
        out.append("")

    if c["repeated_openers"]:
        any_finding = True
        out.append(f"### Consecutive Repeated Openers ({len(c['repeated_openers'])})")
        for item in c["repeated_openers"]:
            out.append(f"- **L{item['line']}** (`{item['opener']}` x{item['count']}): \"{item['preview']}\"")
        out.append("")

    if c["bare_pronoun_openers"]:
        any_finding = True
        out.append(f"### Bare \"This/It\" Openers ({len(c['bare_pronoun_openers'])})")
        for item in c["bare_pronoun_openers"]:
            out.append(f"- **L{item['line']}**: \"{item['sentence']}\"")
        out.append("")

    if c["long_paragraphs"]:
        any_finding = True
        out.append(f"### Long Paragraphs >120 Words ({len(c['long_paragraphs'])})")
        for item in c["long_paragraphs"]:
            out.append(f"- **L{item['line']}** ({item['words']}w): \"{item['preview']}\"")
        out.append("")

    if r["over_30_words"]:
        any_finding = True
        out.append(f"### Long Sentences >30 Words ({len(r['over_30_words'])})")
        for item in r["over_30_words"]:
            out.append(f"- **L{item['line']}** ({item['words']}w): \"{item['sentence']}\"")
        out.append("")

    if f["literal_bluf"]:
        any_finding = True
        out.append(f"### Literal \"BLUF\" Label Detected ({len(f['literal_bluf'])})")
        for item in f["literal_bluf"]:
            out.append(f"- **L{item['line']}** ({item['where']}): \"{item['text']}\" — remove the literal label and let the opening carry the conclusion.")
        out.append("")

    if f["ai_tells"]:
        any_finding = True
        out.append(f"### High-Precision AI-Tell Matches ({len(f['ai_tells'])})")
        for item in f["ai_tells"]:
            out.append(f"- **L{item['line']}** `{item['pattern']}` (`{item['match']}`): \"{item['context']}\"")
        out.append("")

    if not any_finding:
        out.append("- No mechanical rhythm, opener, generic-heading, or high-precision AI-tell flags triggered.")

    return "\n".join(out).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Markdown-aware editorial X-ray for technical reports."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default="-",
        help="Path to Markdown file, or '-' to read from stdin (default: stdin).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON instead of Markdown.",
    )
    args = parser.parse_args(argv)

    if args.path == "-":
        raw = sys.stdin.read()
        source_label = "stdin"
    else:
        file_path = Path(args.path)
        if not file_path.is_file():
            print(f"Error: file not found: {args.path}", file=sys.stderr)
            return 2
        raw = file_path.read_text(encoding="utf-8")
        source_label = str(file_path)

    report = analyze_document(raw)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report, source_label), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
