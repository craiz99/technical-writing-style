"""Unit tests for skills/technical-writing-style/scripts/prose_audit.py."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT_DIR = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "technical-writing-style"
    / "scripts"
)
sys.path.insert(0, str(SCRIPT_DIR))

import prose_audit  # noqa: E402


class TestMarkdownExtraction(unittest.TestCase):
    def test_strips_frontmatter_code_tables_blockquotes_and_comments(self) -> None:
        doc = """---
title: Ignored frontmatter
---

<!-- Hidden comment with delve and pivotal -->

# Main Claim

> Quoted text that should be ignored even if it says delve.

```python
# Code block should not count
def delve():
    return "pivotal"
```

| Col A | Col B |
| :--- | :--- |
| delve | pivotal |

Real paragraph referencing `v2.1.0` and [the API docs](https://example.com/a.b.c).

- First bullet item.
- Second bullet item.
"""
        report = prose_audit.analyze_document(doc)
        self.assertEqual(report["summary"]["paragraph_count"], 1)
        self.assertEqual(report["rhythm"]["sentence_count"], 1)
        self.assertEqual(report["flags"]["ai_tells"], [])
        self.assertEqual(len(report["headings"]["outline"]), 1)
        self.assertEqual(report["headings"]["outline"][0]["text"], "Main Claim")
        self.assertGreater(report["summary"]["list_words"], 0)


class TestSentenceSplitting(unittest.TestCase):
    def test_protects_abbreviations_decimals_and_versions(self) -> None:
        text = (
            "Dr. Patel measured p95 latency at 2.4 ms on v2.1.0 (e.g. under 500 rps). "
            "Throughput rose 18.5% vs. the baseline."
        )
        sents = prose_audit.split_sentences(text)
        self.assertEqual(len(sents), 2)
        self.assertIn("2.4 ms", sents[0])
        self.assertIn("vs. the baseline.", sents[1])


class TestRhythmAndCohesion(unittest.TestCase):
    def test_detects_flat_stretch_and_repeated_openers(self) -> None:
        doc = (
            "## Analysis\n\n"
            "The worker reads every incoming message from the primary Kafka partition cleanly. "
            "The worker parses every incoming payload using the standard JSON schema validator. "
            "The worker writes every validated record into the regional Postgres replica quickly.\n"
        )
        report = prose_audit.analyze_document(doc)
        self.assertEqual(len(report["rhythm"]["flat_stretches"]), 1)
        self.assertEqual(len(report["cohesion"]["repeated_openers"]), 1)
        self.assertEqual(report["cohesion"]["repeated_openers"][0]["opener"], "the worker")
        self.assertEqual(len(report["headings"]["generic_headings"]), 1)

    def test_detects_staccato_chain(self) -> None:
        doc = "Latency spiked. Workers stalled. Queues filled up. Alerts fired immediately.\n"
        report = prose_audit.analyze_document(doc)
        self.assertEqual(len(report["rhythm"]["staccato_chains"]), 1)
        self.assertEqual(report["rhythm"]["staccato_chains"][0]["count"], 4)

    def test_varied_prose_achieves_higher_cv_than_uniform_prose(self) -> None:
        uniform = (
            "The service processes incoming webhook events from external partners every minute. "
            "The pipeline validates incoming JSON payloads against versioned schema definitions now. "
            "The database records incoming delivery attempts inside partitioned storage tables daily. "
            "The monitor evaluates incoming error counters across regional worker clusters hourly. "
            "The scheduler dispatches incoming retry tasks whenever transient network timeouts happen.\n"
        )
        varied = (
            "Checkout timeouts drop by 42% once we move analytics writes off the request path. "
            "Right now, every checkout call blocks until the analytics database confirms an insert, "
            "so any background compaction stalls paying customers. "
            "An async queue breaks that coupling cleanly. "
            "When traffic spikes during flash sales, the queue absorbs bursts for up to 20 minutes "
            "without dropping events or slowing checkout p99. "
            "No schema migration is required.\n"
        )
        r_uni = prose_audit.analyze_document(uniform)
        r_var = prose_audit.analyze_document(varied)
        self.assertLess(r_uni["rhythm"]["cv"], 0.25)
        self.assertGreater(r_var["rhythm"]["cv"], 0.35)
        self.assertEqual(r_var["rhythm"]["rhythm_assessment"], "varied")

    def test_detects_ai_tells_bare_pronouns_and_literal_bluf(self) -> None:
        doc = (
            "## BLUF\n\n"
            "It is worth noting that the cache serves as a pivotal layer. "
            "This isn't just a speed fix—it's a reliability shift. "
            "This creates a bottleneck in order to protect writes. "
            "The system may potentially fail under load.\n"
        )
        report = prose_audit.analyze_document(doc)
        self.assertEqual(len(report["flags"]["literal_bluf"]), 1)
        patterns = {t["pattern"] for t in report["flags"]["ai_tells"]}
        self.assertIn("throat_clearing", patterns)
        self.assertIn("copula_avoidance", patterns)
        self.assertIn("ai_vocabulary", patterns)
        self.assertIn("binary_contrast_pivot", patterns)
        self.assertIn("wordy_connector", patterns)
        self.assertIn("stacked_hedge", patterns)
        self.assertGreaterEqual(len(report["cohesion"]["bare_pronoun_openers"]), 1)

    def test_detects_long_paragraph_and_bullet_soup(self) -> None:
        long_para = " ".join(["Word"] * 125) + ".\n"
        report = prose_audit.analyze_document(long_para)
        self.assertEqual(len(report["cohesion"]["long_paragraphs"]), 1)

        bullet_doc = "Short intro sentence here.\n\n" + "\n".join(
            f"- Bullet point number {k} describing another isolated detail in the list."
            for k in range(30)
        )
        b_report = prose_audit.analyze_document(bullet_doc)
        self.assertTrue(b_report["summary"]["bullet_soup_flag"])


class TestCLI(unittest.TestCase):
    def test_json_and_markdown_output_via_stdin(self) -> None:
        sample = "## Claim heading wins\n\nShort sentence. A slightly longer sentence adds clear context for readers.\n"
        buf = io.StringIO()
        old_stdin = sys.stdin
        try:
            sys.stdin = io.StringIO(sample)
            with redirect_stdout(buf):
                rc = prose_audit.main(["--json", "-"])
        finally:
            sys.stdin = old_stdin
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["rhythm"]["sentence_count"], 2)

        buf2 = io.StringIO()
        try:
            sys.stdin = io.StringIO(sample)
            with redirect_stdout(buf2):
                rc2 = prose_audit.main(["-"])
        finally:
            sys.stdin = old_stdin
        self.assertEqual(rc2, 0)
        self.assertIn("# Prose Audit: `stdin`", buf2.getvalue())


if __name__ == "__main__":
    unittest.main()
