#!/usr/bin/env python3
"""Deterministic local checks for the ClearBrief site.

Verifies required service and proof links, required content, featured tool
ordering, local asset references, absence of remote scripts and remote assets,
absence of placeholder text, working local anchors, responsive markup, and
house writing style on visible copy and README text.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
README = ROOT / "README.md"

PRIOR_TOOL_URLS = [
    "https://clearbriefstudios.github.io/csv-dedupe-merge/",
    "https://clearbriefstudios.github.io/csv-column-mapper/",
    "https://clearbriefstudios.github.io/csv-date-format-fixer/",
    "https://clearbriefstudios.github.io/csv-json-schema-check/",
    "https://clearbriefstudios.github.io/unit-price-normalizer/",
    "https://clearbriefstudios.github.io/automation-script-scope-sheet/",
    "https://clearbriefstudios.github.io/json-payload-size-budgeter/",
    "https://clearbriefstudios.github.io/api-payload-diff-checker/",
    "https://clearbriefstudios.github.io/webhook-signature-verifier/",
    "https://clearbriefstudios.github.io/cron-expression-explainer/",
    "https://clearbriefstudios.github.io/cron-to-cloud-scheduler/",
    "https://clearbriefstudios.github.io/timezone-meeting-slot-finder/",
    "https://clearbriefstudios.github.io/invoice-maker/",
    "https://clearbriefstudios.github.io/quotekit/",
    "https://clearbriefstudios.github.io/invoice-late-fee-calculator/",
    "https://clearbriefstudios.github.io/fixed-price-bid-risk/",
    "https://clearbriefstudios.github.io/color-palette-extractor/",
]

REQUIRED_LINKS = [
    "https://ko-fi.com/clearbrief/commissions",
    "mailto:clearbrief.studios@proton.me",
    "https://github.com/clearbriefstudios",
    "https://ko-fi.com/c/5207dfa244",
    "https://majestic-whippet-826.notion.site/ClearBrief-Sample-Tracked-Changes-Proofreading-with-Change-Log-43c4aa3ebb988033b6d8ce6036a7686e",
    "https://ko-fi.com/c/aa3c4510ec",
    "https://majestic-whippet-826.notion.site/ClearBrief-Sample-Editorial-Budget-Guide-with-Fact-Check-Log-43c4aa3ebb9880d8b6ecd81e3589b603",
    "https://ko-fi.com/c/7966fef4a0",
    "https://majestic-whippet-826.notion.site/Source-Cited-Research-Table-43c4aa3ebb98804da15cd2ac8691b2b3",
    "https://clearbriefstudios.github.io/docx-tracked-changes-auditor/",
    "https://clearbriefstudios.github.io/proofreading-changelog-verifier/",
] + PRIOR_TOOL_URLS

REQUIRED_PHRASES = [
    "ClearBrief Studios",
    "Proofreading",
    "USD 9 per 1,000 words",
    "tracked changes",
    "clean copy",
    "style sheet",
    "query log",
    "one revision",
    "2 business days",
    "Sourced SEO article",
    "USD 15 for 800 words",
    "fact-check log",
    "meta title",
    "meta description",
    "two revision",
    "3 business days",
    "Source-cited research table",
    "USD 15 for up to 25 rows",
    "supporting line",
    "audit log",
    "4 business days",
    "Custom thematic research report",
    "scoped quote",
    "DOCX Tracked-Changes Delivery Auditor",
    "Audits Word tracked changes and comments",
    "optional clean copy",
    "Flags unlogged edits and clean-copy mismatches",
    "CSV or Markdown audit log",
    "30 automated tests",
    "Proofreading Change-Log Verifier",
    "Verifies the before and after text",
    "unmatched",
    "unlogged",
    "exports an audit log",
    "22 automated tests",
]

FORBIDDEN_PLACEHOLDER_PATTERNS = [
    r"lorem\s+ipsum",
    r"\bplaceholder\b",
    r"\bcoming\s+soon\b",
    r"\btbd\b",
    r"\btodo\b",
    r"\bfixme\b",
    r"example\.com",
    r"testgpt",
    r"carlos\s+ramirez",
    r"rambiz",
    r"felyri",
    r"insert\s+here",
    r"your\s+name",
]

DASHES = re.compile(r"\s*[\u2014\u2013]\s*")
NUMBER_RANGE = re.compile(r"(\d)\s*[\u2014\u2013]\s*(\d)")
TRIPLET = re.compile(
    r"\b\w+(?:[ -]\w+)?,\s+\w+(?:[ -]\w+)?\s+and\s+\w+(?:[ -]\w+)?", re.IGNORECASE
)
NOT_JUST = re.compile(r"\bnot just\b[^.]{0,80}\but\b", re.IGNORECASE)


def writing_style_issues(text: str) -> list[str]:
    value = str(text or "")
    found = []
    if "\u2014" in value or "\u2013" in value:
        found.append("em or en dash")
    if TRIPLET.search(value):
        found.append("three-item list")
    if NOT_JUST.search(value):
        found.append("not just X but Y")
    return found


class SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.hrefs: list[str] = []
        self.srcs: list[str] = []
        self.script_srcs: list[str | None] = []
        self.link_hrefs: list[str] = []
        self.text_chunks: list[str] = []
        self.style_chunks: list[str] = []
        self.meta_contents: list[str] = []
        self.alt_texts: list[str] = []
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.skip_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {key: value or "" for key, value in attrs}
        self.tags.append((tag, data))
        if "id" in data:
            self.ids.add(data["id"])
        if "href" in data:
            self.hrefs.append(data["href"])
            if tag == "link":
                self.link_hrefs.append(data["href"])
        if "src" in data:
            self.srcs.append(data["src"])
        if tag == "script":
            self.script_srcs.append(data.get("src"))
        if tag == "meta" and "content" in data:
            self.meta_contents.append(data["content"])
        if "alt" in data:
            self.alt_texts.append(data["alt"])
        if "aria-label" in data:
            self.meta_contents.append(data["aria-label"])
        if tag in ("style", "script"):
            self.skip_stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if self.skip_stack and self.skip_stack[-1] == tag:
            self.skip_stack.pop()

    def handle_data(self, data: str) -> None:
        if self.skip_stack:
            if self.skip_stack[-1] == "style":
                self.style_chunks.append(data)
            return
        if data.strip():
            self.text_chunks.append(data.strip())


def main() -> int:
    failures: list[str] = []
    checks = 0

    def check(condition: bool, label: str) -> None:
        nonlocal checks
        checks += 1
        if not condition:
            failures.append(label)

    if not INDEX.exists():
        print("FAIL index.html is missing")
        return 1
    if not README.exists():
        print("FAIL README.md is missing")
        return 1

    html = INDEX.read_text(encoding="utf-8")
    readme = README.read_text(encoding="utf-8")
    parser = SiteParser()
    parser.feed(html)
    parser.close()

    visible_text = " ".join(parser.text_chunks + parser.meta_contents + parser.alt_texts)
    visible_lower = visible_text.lower()
    hrefs = parser.hrefs

    # Required links and featured tool first among tool links.
    for url in REQUIRED_LINKS:
        check(url in hrefs, f"missing link: {url}")

    new_featured_url = "https://clearbriefstudios.github.io/docx-tracked-changes-auditor/"
    featured_url = "https://clearbriefstudios.github.io/proofreading-changelog-verifier/"
    new_featured_index = hrefs.index(new_featured_url) if new_featured_url in hrefs else -1
    featured_index = hrefs.index(featured_url) if featured_url in hrefs else -1
    first_prior_index = min(
        (hrefs.index(url) for url in PRIOR_TOOL_URLS if url in hrefs),
        default=-1,
    )
    check(
        new_featured_index != -1 and featured_index != -1,
        "both featured tool links must be present",
    )
    check(
        new_featured_index != -1 and featured_index != -1 and new_featured_index < featured_index,
        "new DOCX auditor must appear before the Proofreading Change-Log Verifier",
    )
    check(
        featured_index != -1 and (first_prior_index == -1 or featured_index < first_prior_index),
        "featured verifier link must appear before prior tool links",
    )
    featured_card_hrefs = [
        data.get("href", "")
        for tag, data in parser.tags
        if tag == "a" and "featured-card" in data.get("class", "").split()
    ]
    check(
        len(featured_card_hrefs) >= 2 and featured_card_hrefs[0] == new_featured_url,
        "new DOCX auditor card must be first featured portfolio card",
    )
    check(
        len(featured_card_hrefs) >= 2 and featured_card_hrefs[1] == featured_url,
        "Proofreading Change-Log Verifier card must be second featured portfolio card",
    )

    # Required service copy and proof links. Required tool copy.
    for phrase in REQUIRED_PHRASES:
        check(phrase.lower() in visible_lower, f"missing content: {phrase}")

    # Local logo and assets.
    check("clearbrief-logo.png" in parser.srcs, "local logo clearbrief-logo.png is not referenced")
    check((ROOT / "clearbrief-logo.png").is_file(), "local logo file is missing")
    for src in parser.srcs:
        if re.match(r"^(https?:)?//", src, re.IGNORECASE):
            check(False, f"remote asset source: {src}")
        elif not src.startswith("data:"):
            local_path = (ROOT / src.lstrip("/")).resolve()
            check(
                local_path.is_file() and str(local_path).startswith(str(ROOT.resolve())),
                f"missing local asset: {src}",
            )

    # No remote scripts, stylesheets, fonts or CSS imports.
    for src in parser.script_srcs:
        if src is not None:
            check(not re.match(r"^(https?:)?//", src, re.IGNORECASE), f"remote script: {src}")
    for href in parser.link_hrefs:
        check(not re.match(r"^(https?:)?//", href, re.IGNORECASE), f"remote link asset: {href}")
    style_text = " ".join(parser.style_chunks)
    check("@import" not in style_text.lower(), "CSS @import is not allowed")
    check(
        not re.search(r"url\(\s*['\"]?(https?:)?//", style_text, re.IGNORECASE),
        "remote CSS url() asset is not allowed",
    )
    check(
        not re.search(r"<script[^>]+src=", html, re.IGNORECASE),
        "remote or external script tag is not allowed",
    )

    # Placeholder and disallowed copy.
    for pattern in FORBIDDEN_PLACEHOLDER_PATTERNS:
        check(
            not re.search(pattern, visible_text, re.IGNORECASE),
            f"disallowed placeholder text matches: {pattern}",
        )
        check(
            not re.search(pattern, readme, re.IGNORECASE),
            f"disallowed placeholder text in README matches: {pattern}",
        )

    # Local anchors.
    for href in hrefs:
        if href.startswith("#"):
            target = href[1:]
            check(bool(target) and target in parser.ids, f"broken local anchor: {href}")

    # Responsive markup and mobile nav wrapping.
    viewport = any(
        tag == "meta"
        and data.get("name", "").lower() == "viewport"
        and "width=device-width" in data.get("content", "")
        for tag, data in parser.tags
    )
    check(viewport, "missing responsive viewport meta")
    check("flex-wrap: wrap" in style_text, "navigation must wrap with flex-wrap: wrap")
    check("@media" in style_text, "missing responsive media query")
    check("minmax(min(100%" in style_text, "grid must shrink safely on narrow screens")

    # Header keeps .wrap horizontal padding and anchors clear the sticky header.
    header_blocks = re.findall(r"\.header-inner\s*\{([^}]*)\}", style_text)
    check(bool(header_blocks), "missing .header-inner CSS rule")
    header_horizontal_safe = True
    for block in header_blocks:
        for shorthand in re.findall(r"(?:^|;)\s*padding\s*:\s*([^;]+)", block):
            values = shorthand.split()
            horizontal = values[1] if len(values) > 1 else values[0]
            if horizontal in ("0", "0px"):
                header_horizontal_safe = False
    check(
        header_horizontal_safe,
        ".header-inner must not zero .wrap horizontal padding",
    )
    scroll_padding_values = [
        float(value)
        for value in re.findall(r"scroll-padding-top\s*:\s*(\d+(?:\.\d+)?)px", style_text)
    ]
    check(
        bool(scroll_padding_values) and min(scroll_padding_values) >= 65,
        "sticky header needs html scroll-padding-top of at least 65px",
    )

    # House writing style on visible copy and README.
    check(not writing_style_issues(visible_text), "house style issue in visible copy: " + ", ".join(writing_style_issues(visible_text)))
    check(not writing_style_issues(readme), "house style issue in README: " + ", ".join(writing_style_issues(readme)))

    # README content.
    check("ClearBrief" in readme, "README must describe ClearBrief")
    check("https://clearbriefstudios.github.io/" in readme, "README must list the site home")
    check(new_featured_url in readme, "README must list the new featured DOCX auditor page")
    check(featured_url in readme, "README must list the featured verifier page")

    if failures:
        print(f"FAIL {len(failures)} of {checks} checks failed")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"PASS {checks} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
