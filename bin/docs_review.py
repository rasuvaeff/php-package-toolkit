#!/usr/bin/env python3
"""docs_review — semantic README.md ↔ README.ru.md drift report for LLM review.

bin/package-audit (via readme_sync_check.py) compares what a translation must
keep equal: heading levels, fence languages, external URLs, relative links,
anchor counts. That catches structural drift but never the subtler kind: a
paragraph that translated the *previous* version of the text, a section whose
RU half lost an argument while its heading stayed, examples that grew on the
EN side and stayed short on the RU side.

docs_review.py feeds that second kind to an LLM. For every top-level section
(`## …`) it computes a signature — words outside fences, fences with their
languages, links — pairs the sections by position (readme_sync_check already
guarantees the heading-level sequences match), and flags pairs whose
signatures are far apart. The flagged pairs are then rendered with the FULL
text of both sides, headed by a short instruction, so the report is a
self-contained review prompt: hand it to an agent (or read it yourself), and
the EN text is the guideline the RU half is judged against.

Usage (normally called through `bin/dev docs-review [pkgs]`, which runs it per
package and writes one combined report):
  bin/docs_review.py <package-dir>            print the report (or nothing)
  bin/docs_review.py <package-dir> --quiet    exit code only

Exit codes: 0 — nothing to review (or only clean sections), 1 — structural
drift found, delegate to readme_sync_check.py first, 2 — usage error.
Suspicions themselves do not affect the exit code: a signature gap is a hint
for review, not a verdict.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Sections shorter than this are noise (License, install one-liner).
MIN_EN_WORDS = 40
# A short-but-real section (Configuration, Security…) whose other half is
# EMPTY is drift no matter the ratio — flagged outright below this size.
EMPTY_SIDE_WORDS = 30
# A flagged pair: the longer side exceeds this multiple of the shorter one.
RATIO = 2.2
# Full text of a flagged section is truncated at this many lines.
MAX_BODY_LINES = 140


def strip_fences(text: str) -> tuple[str, int]:
    """Return (text without fenced blocks, list of fence languages)."""
    languages = re.findall(r"^```(\w[\w+-]*)\s*$", text, re.M)
    outside = re.sub(r"^```.*?^```\s*$", "", text, flags=re.M | re.S)
    return outside, languages


def word_count(text: str) -> int:
    return len(re.findall(r"\w+", text))


def link_count(text: str) -> int:
    return len(re.findall(r"\]\(", text))


class Section:
    def __init__(self, title: str, body: str) -> None:
        self.title = title
        self.body = body.rstrip()
        outside, languages = strip_fences(self.body)
        self.words = word_count(outside)
        self.fences = languages
        self.links = link_count(self.body)

    @property
    def plain_title(self) -> str:
        return re.sub(r"\s+", " ", self.title.strip()) or "(intro)"


def sections(text: str) -> list[Section]:
    """Split on top-level `## ` headings; the text before the first one is the
    intro section. Heading level 1 (# title) and level 3+ (###) belong to the
    section they sit in."""
    parts = re.split(r"^## ", text, flags=re.M)
    result: list[Section] = []
    first = parts[0]
    if first.strip():
        result.append(Section("(intro)", re.sub(r"^#\s+[^\n]*\n", "", first)))
    for part in parts[1:]:
        title, _, body = part.partition("\n")
        result.append(Section(title, body))
    return result


def suspect_reasons(en: Section, ru: Section) -> list[str]:
    reasons: list[str] = []
    if en.words >= EMPTY_SIDE_WORDS and ru.words == 0:
        reasons.append(f"RU section is empty (EN prose is {en.words} words)")
    if ru.words >= EMPTY_SIDE_WORDS and en.words == 0:
        reasons.append(f"EN section is empty (RU prose is {ru.words} words)")
    if en.words >= MIN_EN_WORDS and en.words > RATIO * max(ru.words, 1):
        reasons.append(f"EN prose is {en.words} words vs RU {ru.words}")
    if ru.words >= MIN_EN_WORDS and ru.words > RATIO * max(en.words, 1):
        reasons.append(f"RU prose is {ru.words} words vs EN {en.words}")
    if len(en.fences) >= 2 and len(ru.fences) == 0:
        reasons.append(f"EN has {len(en.fences)} code fences, RU has none")
    if len(ru.fences) >= 2 and len(en.fences) == 0:
        reasons.append(f"RU has {len(ru.fences)} code fences, EN has none")
    if en.links >= 3 and ru.links == 0:
        reasons.append(f"EN has {en.links} links, RU has none")
    if ru.links >= 3 and en.links == 0:
        reasons.append(f"RU has {ru.links} links, EN has none")
    return reasons


def truncate(body: str, limit: int = MAX_BODY_LINES) -> str:
    lines = body.splitlines()
    if len(lines) <= limit:
        return body
    return "\n".join(lines[:limit]) + f"\n… (truncated, {len(lines) - limit} more lines)"


def report(pkg: str, en: str, ru: str) -> str | None:
    """Return the LLM-ready report for one package, or None when clean."""
    import subprocess

    sync = subprocess.run(
        [sys.executable, str(Path(__file__).parent / "readme_sync_check.py"), pkg],
        capture_output=True,
        text=True,
    )
    if sync.returncode != 0:
        return (
            f"# docs-review: {pkg}\n\n"
            "Structural drift already found by readme_sync_check — fix it first, "
            "section pairing below would be meaningless:\n\n"
            + "\n".join(f"- {line}" for line in sync.stdout.strip().splitlines())
            + "\n"
        )

    en_secs, ru_secs = sections(en), sections(ru)
    flagged: list[tuple[Section, Section, list[str]]] = []
    for en_s, ru_s in zip(en_secs, ru_secs):
        reasons = suspect_reasons(en_s, ru_s)
        if reasons:
            flagged.append((en_s, ru_s, reasons))

    if not flagged:
        return None

    out = [
        f"# docs-review: {pkg}",
        "",
        "Below are README section pairs whose structural signatures diverge far "
        "enough to suspect semantic drift: the RU half may translate an older "
        "version of the text, lose an argument, or drop examples. The EN text is "
        "the guideline; judge each pair and report per section: `OK` or "
        "`DRIFT: <what is stale/missing>`. Pure translation length differences "
        "are not drift.",
        "",
    ]
    for en_s, ru_s, reasons in flagged:
        out.append(f"## Section: {en_s.plain_title}")
        out.append("")
        out.append(f"Signature EN: {en_s.words} words, fences: {en_s.fences or 'none'}, links: {en_s.links}")
        out.append(f"Signature RU: {ru_s.words} words, fences: {ru_s.fences or 'none'}, links: {ru_s.links}")
        out.append(f"Suspicion: {'; '.join(reasons)}")
        out.append("")
        out.append("### EN (guideline)")
        out.append("")
        out.append("```markdown")
        out.append(truncate(en_s.body))
        out.append("```")
        out.append("")
        out.append("### RU (under review)")
        out.append("")
        out.append("```markdown")
        out.append(truncate(ru_s.body))
        out.append("```")
        out.append("")
    return "\n".join(out)


def main() -> int:
    args = sys.argv[1:]
    quiet = "--quiet" in args
    args = [a for a in args if a != "--quiet"]
    if len(args) != 1:
        print(__doc__)
        return 2

    pkg = args[0]
    en_path, ru_path = Path(pkg) / "README.md", Path(pkg) / "README.ru.md"
    if not en_path.is_file() or not ru_path.is_file():
        return 0

    text = report(pkg, en_path.read_text(encoding="utf-8"), ru_path.read_text(encoding="utf-8"))
    if text is None:
        return 0
    if not quiet:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
