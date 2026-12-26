#!/usr/bin/env python3
"""readme_sync_check — structural sync between README.md and README.ru.md.

The root AGENTS.md rule: any edit to README.md must land in README.ru.md in the
same commit; a PR touching only one version is incomplete. Over time the pair
drifts silently — a section added to one file only, a code example reworked on
one side, a link updated in one language. This check compares the two files
structurally, so the drift is caught by `bin/package-audit` without anybody
having to re-read both files by eye.

What is compared (text may differ — it is a translation):
  - the sequence of heading levels (##, ###, …)
  - code fences: count and the multiset of fence languages
  - external URLs: base URLs (the #fragment is allowed to be localized)
  - relative links: after normalizing the `.ru.md` suffix (docs/cookbook.md in
    README.md legitimately pairs with docs/cookbook.ru.md in README.ru.md)
  - the number of in-page anchor links (their text is localized)

What is exempted on purpose:
  - the language switch pair: README.md links `README.ru.md`, README.ru.md links
    `README.md`
  - heading text, link text, prose

Output: one line per finding, prefixed `ERROR:` or `WARN:`; exit code is
non-zero when at least one ERROR was printed. `bin/package-audit` calls this
for every package that carries a README.ru.md; a package without one is
reported WARN by package-audit itself.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def heading_levels(text: str) -> list[int]:
    return [len(m.group(1)) for m in re.finditer(r"^(#+)\s", text, re.M)]


def fence_languages(text: str) -> list[str]:
    return sorted(re.findall(r"^```(\w[\w+-]*)\s*$", text, re.M))


def link_urls(text: str) -> set[str]:
    return set(re.findall(r"\]\(([^)\s]+)", text))


def is_external(url: str) -> bool:
    return url.startswith(("http://", "https://"))


def strip_fragment(url: str) -> str:
    return url.split("#", 1)[0]


def normalize_relative(url: str) -> str:
    """docs/cookbook.ru.md pairs with docs/cookbook.md in the other language."""
    if url.endswith(".ru.md"):
        return url[: -len(".ru.md")]
    return url[: -len(".md")] if url.endswith(".md") else url


def findings(en: str, ru: str) -> list[str]:
    out: list[str] = []

    en_levels = heading_levels(en)
    ru_levels = heading_levels(ru)
    if en_levels != ru_levels:
        first = next(
            (i for i, (a, b) in enumerate(zip(en_levels, ru_levels)) if a != b),
            min(len(en_levels), len(ru_levels)),
        )
        out.append(
            f"ERROR: heading level sequences differ (EN has {len(en_levels)} headings, "
            f"RU has {len(ru_levels)}, first difference at position {first + 1})"
        )

    en_fences = fence_languages(en)
    ru_fences = fence_languages(ru)
    if en_fences != ru_fences:
        out.append(
            f"ERROR: code fence languages differ "
            f"(EN {len(en_fences)}: {en_fences} vs RU {len(ru_fences)}: {ru_fences})"
        )

    en_urls = link_urls(en) - {"README.ru.md", "README.md"}
    ru_urls = link_urls(ru) - {"README.ru.md", "README.md"}

    en_ext = {strip_fragment(u) for u in en_urls if is_external(u)}
    ru_ext = {strip_fragment(u) for u in ru_urls if is_external(u)}
    if en_ext != ru_ext:
        en_only = sorted(en_ext - ru_ext)
        ru_only = sorted(ru_ext - en_ext)
        out.append(
            f"ERROR: external URLs differ "
            f"(EN only: {en_only or '[]'}, RU only: {ru_only or '[]'})"
        )

    en_rel = {normalize_relative(u) for u in en_urls if not is_external(u) and not u.startswith("#")}
    ru_rel = {normalize_relative(u) for u in ru_urls if not is_external(u) and not u.startswith("#")}
    if en_rel != ru_rel:
        en_only = sorted(en_rel - ru_rel)
        ru_only = sorted(ru_rel - en_rel)
        out.append(
            f"ERROR: relative links differ "
            f"(EN only: {en_only or '[]'}, RU only: {ru_only or '[]'})"
        )

    en_anchors = [u for u in en_urls if u.startswith("#")]
    ru_anchors = [u for u in ru_urls if u.startswith("#")]
    if len(en_anchors) != len(ru_anchors):
        out.append(
            f"ERROR: in-page anchor count differs (EN {len(en_anchors)} vs RU {len(ru_anchors)})"
        )

    return out


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    pkg = Path(sys.argv[1])
    en = pkg / "README.md"
    ru = pkg / "README.ru.md"

    errors = 0
    if not en.is_file():
        # package-audit's required-files check reports the missing README.md already.
        return 0
    if not ru.is_file():
        print(
            "WARN: README.ru.md is missing; every README.md rule is mirrored in it "
            "(AGENTS.md: a PR touching only one version is incomplete)"
        )
        return 0

    for line in findings(en.read_text(encoding="utf-8"), ru.read_text(encoding="utf-8")):
        print(line)
        if line.startswith("ERROR:"):
            errors += 1

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
