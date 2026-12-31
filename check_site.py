#!/usr/bin/env python3
"""Deterministic local checks for the ClearBrief site.

Verifies service cards with fixed prices, email order links and Ko-fi commission
order links, local branded sample pages built from real proof content, the two
reviewed live tool links, removal of unrelated old utility links, local asset
references, absence of remote scripts or assets, absence of placeholder copy and
first-person singular copy, working local links and anchors, responsive CSS down
to 360px, and house writing style on visible copy and README text.
"""

from __future__ import annotations

import html as html_lib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
README = ROOT / "README.md"
SAMPLES_CSS = ROOT / "samples" / "samples.css"
SAMPLE_INDEX = ROOT / "samples" / "index.html"
LOGO = ROOT / "clearbrief-logo.png"

REVIEWED_TOOL_URLS = [
    "https://clearbriefstudios.github.io/multilingual-editorial-parity-auditor/",
    "https://clearbriefstudios.github.io/source-cited-scenario-model-auditor/",
    "https://clearbriefstudios.github.io/research-table-evidence-auditor/",
    "https://clearbriefstudios.github.io/docx-tracked-changes-auditor/",
    "https://clearbriefstudios.github.io/proofreading-changelog-verifier/",
]

REMOVED_TOOL_SLUGS = [
    "csv-dedupe-merge",
    "csv-column-mapper",
    "csv-date-format-fixer",
    "csv-json-schema-check",
    "unit-price-normalizer",
    "automation-script-scope-sheet",
    "json-payload-size-budgeter",
    "api-payload-diff-checker",
    "webhook-signature-verifier",
    "cron-expression-explainer",
    "cron-to-cloud-scheduler",
    "timezone-meeting-slot-finder",
    "invoice-maker",
    "quotekit",
    "invoice-late-fee-calculator",
    "fixed-price-bid-risk",
    "color-palette-extractor",
]

REMOVED_TOOL_URLS = [
    f"https://clearbriefstudios.github.io/{slug}/" for slug in REMOVED_TOOL_SLUGS
]

SAMPLE_LINKS = [
    "samples/proofreading/",
    "samples/sourced-article/",
    "samples/research-table/",
]

ORDER_MAILTO_LINKS = [
    "mailto:clearbrief.studios@proton.me?subject=Proofreading%20order",
    "mailto:clearbrief.studios@proton.me?subject=Sourced%20SEO%20article%20order",
    "mailto:clearbrief.studios@proton.me?subject=Research%20table%20order",
]

KOFI_COMMISSIONS_URL = "https://ko-fi.com/clearbrief/commissions"

SERVICE_CARDS = [
    (
        "Proofreading",
        "USD 9 per 1,000 words",
        "mailto:clearbrief.studios@proton.me?subject=Proofreading%20order",
        "samples/proofreading/",
    ),
    (
        "Sourced SEO article",
        "USD 15 for 800 words",
        "mailto:clearbrief.studios@proton.me?subject=Sourced%20SEO%20article%20order",
        "samples/sourced-article/",
    ),
    (
        "Source-cited research table",
        "USD 15 for up to 25 rows",
        "mailto:clearbrief.studios@proton.me?subject=Research%20table%20order",
        "samples/research-table/",
    ),
]

REQUIRED_LINKS = [
    "mailto:clearbrief.studios@proton.me",
    "https://github.com/clearbriefstudios",
    KOFI_COMMISSIONS_URL,
] + REVIEWED_TOOL_URLS + SAMPLE_LINKS + ORDER_MAILTO_LINKS

AGENCY_HEADING = "For editorial and translation agencies"

AGENCY_PARAGRAPHS = [
    (
        "ClearBrief Studios provides confidential white-label overflow for agency teams. "
        "Work is delivered under your brand with fixed unit pricing and clear turnaround."
    ),
    (
        "Tracked-changes proofreading is USD 9 per 1,000 words in 2 business days. "
        "Source-cited research tables are USD 15 for up to 25 rows. "
        "Sourced articles are USD 15 for 800 words."
    ),
    (
        "Send a short brief and one sample file for a paid trial batch: "
        "clearbrief.studios@proton.me. You can also order a USD 15 done-for-you audit directly "
        "on Ko-fi: https://ko-fi.com/clearbrief/commissions"
    ),
]

REQUIRED_PHRASES = [
    "ClearBrief Studios",
    "Email to order",
    "Public proofreading sample",
    "Public sourced article sample",
    "Public research table sample",
    "public proof",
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
    "Multilingual Editorial Parity Auditor",
    "Checks source and translated articles for parity",
    "Segment alignment follows IDs or block order",
    "heading structure and links",
    "Citation markers are checked too",
    "Dates and numbers are normalized across English and Spanish",
    "Currencies and units are normalized for comparison",
    "Glossary terms and allowed variants are checked against the source",
    "Order on Ko-fi",
    "Fixed-price commissions can be requested and paid on Ko-fi",
    "segment CSV and a Markdown parity report",
    "separate exceptions CSV lists issues",
    "Source-Cited Scenario Model Auditor",
    "Checks source-cited scenario models from CSV",
    "Supported formulas are evaluated in dependency order",
    "unit checks and scenario overrides",
    "Input quotes are verified against saved snapshots",
    "calculated CSV results and a Markdown audit",
    "Research Table Evidence and Conflict Auditor",
    "Checks a research table against saved source pages",
    "Rows are compared with their source notes",
    "values and dates",
    "duplicate entries and conflicting claims",
    "Missing source pages are flagged",
    "verified audit CSV",
    "Markdown summary",
    "exceptions listed separately",
    "DOCX Tracked-Changes Delivery Auditor",
    "Checks tracked Word edits and comments",
    "change log and an optional clean copy",
    "Flags edits missing from the log",
    "mismatches in the clean copy",
    "exports an audit log",
    "Proofreading Change-Log Verifier",
    "Checks before and after text",
    "submitted change log",
    "unmatched or unlogged edits",
    "exports an audit record",
]

SAMPLE_SPECS = {
    "samples/proofreading/index.html": {
        "mailto_subject": "mailto:clearbrief.studios@proton.me?subject=Proofreading%20order",
        "content": [
            "Tracked-changes proofreading sample",
            "Public proof sample",
            "Before (original)",
            "After (corrected)",
            "Operations note: support inbox handover",
            "stays with the sales team",
            "stay with the sales team",
            "Each agent answer from the shared queue",
            "Each agent answers from the shared queue",
            "Software licences",
            "12/03/26",
            "12 March 2026",
            "the the wording",
            "recieve",
            "subject-verb agreement",
            "inconsistent date format",
            "comma splice",
            "heading does not match the section",
            "run-on sentence",
            "doubled word",
            "misspelled word",
            "9 edits are logged",
            "real proofreading sample fixture",
        ],
        "min_rows": 10,
    },
    "samples/sourced-article/index.html": {
        "mailto_subject": "mailto:clearbrief.studios@proton.me?subject=Sourced%20SEO%20article%20order",
        "content": [
            "What Small Teams Pay for Editorial Work and Verified Data",
            "Start with the unit a buyer can compare",
            "ProofreadingServices.com",
            "USD 10.45 for a 250-word page",
            "USD 41.80 for 1,000 words",
            "USD 83.60",
            "Verblio",
            "USD 0.16 per word",
            "USD 128",
            "UpLead",
            "USD 99 per month",
            "BookYourData",
            "USD 499",
            "Fact-check log",
            "Checked 20 December 2026",
            "Verified",
            "Calculated",
        ],
        "hrefs": [
            "https://www.proofreadingservices.com/products/service",
            "https://www.verblio.com/pricing",
            "https://www.uplead.com/pricing/",
            "https://www.bookyourdata.com/bespoke",
        ],
        "min_rows": 16,
    },
    "samples/research-table/index.html": {
        "mailto_subject": "mailto:clearbrief.studios@proton.me?subject=Research%20table%20order",
        "content": [
            "Source-cited research table sample",
            "Scope:",
            "Checked date: 2026-12-20",
            "Item",
            "Field",
            "Value",
            "Source URL",
            "Supporting line",
            "Verified",
            "Checked date",
            "Note",
            "Verblio",
            "ProofreadingServices.com",
            "UpLead",
            "$0.16 /word",
            "$10.45",
            "$99 / month",
            "170 Credits",
            "Public pricing page fetched 2026-12-20",
            "Rate card shows per 250-word page",
            "Page says one credit unlocks one contact",
        ],
        "hrefs": [
            "https://www.verblio.com/pricing",
            "https://www.proofreadingservices.com/products/service",
            "https://www.uplead.com/pricing/",
        ],
        "min_rows": 5,
    },
}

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
TRIPLET = re.compile(
    r"\b\w+(?:[ -]\w+)?,\s+\w+(?:[ -]\w+)?\s+and\s+\w+(?:[ -]\w+)?", re.IGNORECASE
)
NOT_JUST = re.compile(r"\bnot just\b[^.]{0,80}\but\b", re.IGNORECASE)
FIRST_PERSON_SINGULAR = re.compile(
    r"\b(?:i|i'm|i've|i'd|i'll|my|mine|me|myself)\b", re.IGNORECASE
)
TEST_WORDING = re.compile(r"\b(?:automated\s+)?tests?\b", re.IGNORECASE)
REMOTE_URL = re.compile(r"^(?:https?:)?//", re.IGNORECASE)
REMOTE_CSS_URL = re.compile(r"url\(\s*['\"]?(?:https?:)?//", re.IGNORECASE)
SITE_TOOL_HREF = re.compile(r"https://clearbriefstudios\.github\.io/([a-z0-9-]+)/")


def writing_style_issues(text: str) -> list[str]:
    value = str(text or "")
    found = []
    if "\u2014" in value or "\u2013" in value:
        found.append("em or en dash")
    if TRIPLET.search(value):
        found.append("three-item list")
    if NOT_JUST.search(value):
        found.append("not just X but Y")
    prose = re.sub(r"\S+@\S+", " ", value)
    prose = re.sub(r"https?://\S+", " ", prose)
    if FIRST_PERSON_SINGULAR.search(prose):
        found.append("first-person singular")
    return found


class SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.hrefs: list[str] = []
        self.srcs: list[str] = []
        self.script_srcs: list[str | None] = []
        self.script_count = 0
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
            self.script_count += 1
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


def local_ref_ok(page_dir: Path, ref: str) -> bool:
    target_part = ref.split("#", 1)[0].split("?", 1)[0]
    if not target_part:
        return True
    if target_part.startswith("/"):
        return False
    target = (page_dir / target_part).resolve()
    try:
        target.relative_to(ROOT.resolve())
    except ValueError:
        return False
    if target.is_dir():
        return (target / "index.html").is_file()
    return target.is_file()


def analyze_page(path: Path, label: str, check) -> tuple[str, SiteParser, str]:
    html = path.read_text(encoding="utf-8")
    parser = SiteParser()
    parser.feed(html)
    parser.close()
    page_dir = path.parent
    visible_text = " ".join(
        parser.text_chunks + parser.meta_contents + parser.alt_texts
    )
    visible_lower = visible_text.lower()
    hrefs = parser.hrefs

    # Required markup structure and local assets.
    check("http-equiv" not in html.lower() and "refresh" not in html.lower(), f"{label}: no meta refresh")
    for src in parser.srcs:
        if REMOTE_URL.match(src):
            check(False, f"{label}: remote asset source: {src}")
        elif not src.startswith("data:"):
            check(local_ref_ok(page_dir, src), f"{label}: missing local asset: {src}")
    for href in parser.link_hrefs:
        check(not REMOTE_URL.match(href), f"{label}: remote link asset: {href}")
        check(local_ref_ok(page_dir, href), f"{label}: missing local stylesheet or asset: {href}")
    check(parser.script_count == 0, f"{label}: static page must not include script tags")
    check(not parser.script_srcs, f"{label}: no script sources allowed")

    # Local links, relative for GitHub Pages subpaths, and local anchors.
    for href in hrefs:
        if href.startswith("#"):
            target = href[1:]
            check(bool(target) and target in parser.ids, f"{label}: broken local anchor: {href}")
        elif href.startswith(("http://", "https://", "mailto:", "tel:")):
            continue
        else:
            check(not href.startswith("/"), f"{label}: local href must be relative for subpath hosting: {href}")
            check(local_ref_ok(page_dir, href), f"{label}: missing local link target: {href}")

    # Inline CSS safety.
    style_text = " ".join(parser.style_chunks)
    check("@import" not in style_text.lower(), f"{label}: CSS @import is not allowed")
    check(not REMOTE_CSS_URL.search(style_text), f"{label}: remote CSS url() asset is not allowed")
    check("@font-face" not in style_text.lower(), f"{label}: custom or remote font faces are not allowed")
    check(
        not re.search(r"<script[^>]+src=", html, re.IGNORECASE),
        f"{label}: remote or external script tag is not allowed",
    )

    # Placeholder and disallowed copy.
    for pattern in FORBIDDEN_PLACEHOLDER_PATTERNS:
        check(
            not re.search(pattern, visible_text, re.IGNORECASE),
            f"{label}: disallowed placeholder text matches: {pattern}",
        )
    check(
        not TEST_WORDING.search(visible_text),
        f"{label}: visible copy must not mention tests or test counts",
    )

    issues = writing_style_issues(visible_text)
    check(not issues, f"{label}: house style issue in visible copy: " + ", ".join(issues))

    return html, parser, visible_lower


def check_style_css(css: str, label: str, check) -> None:
    lower = css.lower()
    check("@import" not in lower, f"{label}: CSS @import is not allowed")
    check(not REMOTE_CSS_URL.search(css), f"{label}: remote CSS url() asset is not allowed")
    check("@font-face" not in lower, f"{label}: custom or remote font faces are not allowed")
    check("flex-wrap: wrap" in css, f"{label}: navigation must wrap with flex-wrap: wrap")
    check("minmax(min(100%" in css, f"{label}: grid must shrink safely on narrow screens")
    widths = [int(value) for value in re.findall(r"@media\s*\([^)]*max-width\s*:\s*(\d+)px", css)]
    check(any(value <= 360 for value in widths), f"{label}: needs a responsive breakpoint at 360px or below")
    check("overflow-wrap" in css, f"{label}: long text must wrap safely")
    header_blocks = re.findall(r"\.header-inner\s*\{([^}]*)\}", css)
    check(bool(header_blocks), f"{label}: missing .header-inner CSS rule")
    header_horizontal_safe = True
    for block in header_blocks:
        for shorthand in re.findall(r"(?:^|;)\s*padding\s*:\s*([^;]+)", block):
            values = shorthand.split()
            horizontal = values[1] if len(values) > 1 else values[0]
            if horizontal in ("0", "0px"):
                header_horizontal_safe = False
    check(header_horizontal_safe, f"{label}: .header-inner must not zero .wrap horizontal padding")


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
    if not SAMPLES_CSS.exists():
        print("FAIL samples/samples.css is missing")
        return 1
    if not LOGO.exists():
        print("FAIL clearbrief-logo.png is missing")
        return 1

    html, parser, visible_lower = analyze_page(INDEX, "index.html", check)
    visible_text = " ".join(parser.text_chunks + parser.meta_contents + parser.alt_texts)
    hrefs = parser.hrefs
    readme = README.read_text(encoding="utf-8")
    html_lower = html.lower()

    # Required links on the home page.
    for url in REQUIRED_LINKS:
        check(url in hrefs, f"missing link: {url}")

    # Reviewed tools stay, unrelated old utility links are removed.
    for url in REVIEWED_TOOL_URLS:
        check(url in hrefs, f"missing reviewed tool link: {url}")
    for slug in REMOVED_TOOL_SLUGS:
        check(slug not in html_lower, f"old unrelated utility slug still on home page: {slug}")
    for url in REMOVED_TOOL_URLS:
        check(url not in hrefs, f"old unrelated utility link still on home page: {url}")

    site_tool_slugs = {slug for slug in SITE_TOOL_HREF.findall(html)}
    allowed_tool_slugs = {
        "multilingual-editorial-parity-auditor",
        "source-cited-scenario-model-auditor",
        "research-table-evidence-auditor",
        "docx-tracked-changes-auditor",
        "proofreading-changelog-verifier",
    }
    check(
        site_tool_slugs <= allowed_tool_slugs,
        "home page promotes unlisted tools: " + ", ".join(sorted(site_tool_slugs - allowed_tool_slugs)),
    )
    check(
        site_tool_slugs == allowed_tool_slugs,
        "home page must promote the five reviewed tools only: "
        + ", ".join(sorted(allowed_tool_slugs - site_tool_slugs)),
    )

    # Ko-fi commission order links stay on the live commissions page, not generic roots.
    check(
        KOFI_COMMISSIONS_URL in hrefs,
        "home page must link to the Ko-fi commissions page",
    )
    kofi_hrefs = [href for href in hrefs if "ko-fi.com" in href.lower()]
    check(
        bool(kofi_hrefs) and all(href == KOFI_COMMISSIONS_URL for href in kofi_hrefs),
        "Ko-fi links must use the commissions page URL, not generic profile links",
    )
    check("notion.site" not in html_lower, "unbranded Notion sample links must be removed from home page")
    check("checkout" not in visible_lower, "home page must not claim checkout works")
    contact_match = re.search(
        r'<section[^>]*id="contact".*?</section>', html, re.DOTALL
    )
    check(bool(contact_match), "home page must include the contact section")
    if contact_match:
        contact_html = contact_match.group(0)
        check(
            f'href="{KOFI_COMMISSIONS_URL}"' in contact_html,
            "contact section must include the Ko-fi commissions link",
        )
        check(
            "Order on Ko-fi" in contact_html,
            "contact section must label the Ko-fi order link",
        )
        check(
            "Fixed-price commissions can be requested and paid on Ko-fi" in contact_html,
            "contact section must explain that commissions can be requested and paid on Ko-fi",
        )

    # White-label agency section: exact copy, mailto link and visible Ko-fi URL.
    agency_match = re.search(
        r'<section[^>]*id="agencies".*?</section>', html, re.DOTALL
    )
    check(bool(agency_match), "home page must include the agency white-label section")
    if agency_match:
        agency_html = agency_match.group(0)
        agency_text = html_lib.unescape(
            re.sub(r"<[^>]+>", "", agency_html)
        )
        agency_text = " ".join(agency_text.split())
        check(
            AGENCY_HEADING in agency_text,
            f"agency section must include heading: {AGENCY_HEADING}",
        )
        for index, paragraph in enumerate(AGENCY_PARAGRAPHS, start=1):
            check(
                paragraph in agency_text,
                f"agency section must include exact paragraph {index}",
            )
        check(
            'href="mailto:clearbrief.studios@proton.me"' in agency_html,
            "agency section must link the email as mailto",
        )
        check(
            f'href="{KOFI_COMMISSIONS_URL}"' in agency_html,
            "agency section must link the Ko-fi commissions URL",
        )
        check(
            KOFI_COMMISSIONS_URL in agency_text,
            "agency section must show the Ko-fi URL as visible link text",
        )
        check(
            "mailto:clearbrief.studios@proton.me" in agency_html
            and ">clearbrief.studios@proton.me</a>" in agency_html,
            "agency section must show the email as visible link text",
        )

    # Service cards: fixed prices, email order links and local branded proof samples.
    service_cards = re.findall(
        r'<article class="card service-card">(.*?)</article>', html, re.DOTALL
    )
    check(len(service_cards) >= 4, "expected the four service cards including the custom report card")
    for name, price, mailto, sample in SERVICE_CARDS:
        matches = [card for card in service_cards if name in card and price in card]
        check(len(matches) == 1, f"service card must pair name and price uniquely: {name} / {price}")
        if matches:
            card = matches[0]
            check(mailto in card, f"service card missing email order link: {name}")
            check("Email to order" in card, f"service card must label email order CTA: {name}")
            check(
                f'href="{KOFI_COMMISSIONS_URL}"' in card,
                f"service card missing Ko-fi order link: {name}",
            )
            check("Order on Ko-fi" in card, f"service card must label Ko-fi order CTA: {name}")
            check(f'href="{sample}"' in card, f"service card missing local public sample link: {name}")
    custom_cards = [card for card in service_cards if "Custom thematic research report" in card]
    check(len(custom_cards) == 1, "custom thematic research report card must be present")
    if custom_cards:
        check(
            "mailto:clearbrief.studios@proton.me" in custom_cards[0],
            "custom report card must offer an email quote link",
        )

    for phrase in REQUIRED_PHRASES:
        check(phrase.lower() in visible_lower, f"missing content: {phrase}")

    # Featured tool cards stay ordered with the multilingual parity auditor first.
    multilingual_featured_url = "https://clearbriefstudios.github.io/multilingual-editorial-parity-auditor/"
    scenario_featured_url = "https://clearbriefstudios.github.io/source-cited-scenario-model-auditor/"
    research_featured_url = "https://clearbriefstudios.github.io/research-table-evidence-auditor/"
    new_featured_url = "https://clearbriefstudios.github.io/docx-tracked-changes-auditor/"
    featured_url = "https://clearbriefstudios.github.io/proofreading-changelog-verifier/"
    multilingual_featured_index = hrefs.index(multilingual_featured_url) if multilingual_featured_url in hrefs else -1
    scenario_featured_index = hrefs.index(scenario_featured_url) if scenario_featured_url in hrefs else -1
    research_featured_index = hrefs.index(research_featured_url) if research_featured_url in hrefs else -1
    new_featured_index = hrefs.index(new_featured_url) if new_featured_url in hrefs else -1
    featured_index = hrefs.index(featured_url) if featured_url in hrefs else -1
    check(
        multilingual_featured_index != -1
        and scenario_featured_index != -1
        and research_featured_index != -1
        and new_featured_index != -1
        and featured_index != -1
        and multilingual_featured_index
        < scenario_featured_index
        < research_featured_index
        < new_featured_index
        < featured_index,
        "Multilingual Editorial Parity Auditor must appear first, above the scenario model, research table, DOCX and Proofreading tools",
    )
    featured_card_hrefs = [
        data.get("href", "")
        for tag, data in parser.tags
        if tag == "a" and "featured-card" in data.get("class", "").split()
    ]
    check(
        len(featured_card_hrefs) == 5 and featured_card_hrefs[0] == multilingual_featured_url,
        "Multilingual Editorial Parity Auditor card must be first featured portfolio card",
    )
    check(
        len(featured_card_hrefs) == 5 and featured_card_hrefs[1] == scenario_featured_url,
        "Source-Cited Scenario Model Auditor card must be second featured portfolio card",
    )
    check(
        len(featured_card_hrefs) == 5 and featured_card_hrefs[2] == research_featured_url,
        "Research Table Evidence and Conflict Auditor card must be third featured portfolio card",
    )
    check(
        len(featured_card_hrefs) == 5 and featured_card_hrefs[3] == new_featured_url,
        "new DOCX auditor card must be fourth featured portfolio card",
    )
    check(
        len(featured_card_hrefs) == 5 and featured_card_hrefs[4] == featured_url,
        "Proofreading Change-Log Verifier card must be fifth featured portfolio card",
    )

    # Local logo on home page and relative subpath safe assets.
    check("clearbrief-logo.png" in parser.srcs, "local logo clearbrief-logo.png is not referenced")
    check(LOGO.is_file(), "local logo file is missing")
    check("samples.css" not in " ".join(parser.link_hrefs), "home page uses inline styles, not samples.css")

    # Inline CSS responsive and sticky header checks for the home page.
    style_text = " ".join(parser.style_chunks)
    viewport = any(
        tag == "meta"
        and data.get("name", "").lower() == "viewport"
        and "width=device-width" in data.get("content", "")
        for tag, data in parser.tags
    )
    check(viewport, "index.html: missing responsive viewport meta")
    check_style_css(style_text, "index.html inline CSS", check)
    scroll_padding_values = [
        float(value)
        for value in re.findall(r"scroll-padding-top\s*:\s*(\d+(?:\.\d+)?)px", style_text)
    ]
    check(
        bool(scroll_padding_values) and min(scroll_padding_values) >= 65,
        "sticky header needs html scroll-padding-top of at least 65px",
    )

    # Shared sample CSS and all three branded local proof pages.
    samples_css_text = SAMPLES_CSS.read_text(encoding="utf-8")
    check_style_css(samples_css_text, "samples.css", check)
    check("overflow-x: auto" in samples_css_text, "samples.css: tables need a horizontal scroll wrapper")
    check("white-space: pre-wrap" in samples_css_text, "samples.css: sample document text must wrap")

    # Proof sample index page at /samples/ with links to the local sample pages.
    check(SAMPLE_INDEX.is_file(), "samples/index.html: proof sample index page is missing")
    if SAMPLE_INDEX.is_file():
        sample_index_html = SAMPLE_INDEX.read_text(encoding="utf-8")
        check(bool(sample_index_html.strip()), "samples/index.html: proof sample index page is empty")
        sample_index_html, sample_index_parser, sample_index_lower = analyze_page(
            SAMPLE_INDEX, "samples/index.html", check
        )
        sample_index_viewport = any(
            tag == "meta"
            and data.get("name", "").lower() == "viewport"
            and "width=device-width" in data.get("content", "")
            for tag, data in sample_index_parser.tags
        )
        check(sample_index_viewport, "samples/index.html: missing responsive viewport meta")
        check(
            "../clearbrief-logo.png" in sample_index_parser.srcs,
            "samples/index.html: missing local logo reference",
        )
        check(
            "samples.css" in sample_index_parser.link_hrefs,
            "samples/index.html: missing shared local CSS link",
        )
        for sample_link in ("proofreading/", "sourced-article/", "research-table/"):
            check(
                sample_link in sample_index_parser.hrefs,
                f"samples/index.html: missing local sample link: {sample_link}",
            )
            check(
                local_ref_ok(SAMPLE_INDEX.parent, sample_link),
                f"samples/index.html: sample link target does not resolve: {sample_link}",
            )
        check("../" in sample_index_parser.hrefs, "samples/index.html: missing back link to site home")
        check(
            any(
                href.startswith("mailto:clearbrief.studios@proton.me")
                for href in sample_index_parser.hrefs
            ),
            "samples/index.html: missing contact mailto link",
        )
        check(
            "published sample produced by clearbrief studios" in sample_index_lower,
            "samples/index.html: missing published sample note",
        )
        check(
            "not a client result" in sample_index_lower or "none is a client result" in sample_index_lower,
            "samples/index.html: missing honest client result disclaimer",
        )
        check(
            not any(slug in sample_index_html.lower() for slug in REMOVED_TOOL_SLUGS),
            "samples/index.html: unrelated utility link found on sample index page",
        )

    for rel_path, spec in SAMPLE_SPECS.items():
        path = ROOT / rel_path
        check(path.is_file(), f"{rel_path}: sample page is missing")
        if not path.is_file():
            continue
        page_html = path.read_text(encoding="utf-8")
        check(bool(page_html.strip()), f"{rel_path}: sample page is empty")
        page_html, page_parser, page_visible_lower = analyze_page(path, rel_path, check)
        page_hrefs = page_parser.hrefs
        page_viewport = any(
            tag == "meta"
            and data.get("name", "").lower() == "viewport"
            and "width=device-width" in data.get("content", "")
            for tag, data in page_parser.tags
        )
        check(page_viewport, f"{rel_path}: missing responsive viewport meta")
        check("../../clearbrief-logo.png" in page_parser.srcs, f"{rel_path}: missing local logo reference")
        check("../samples.css" in page_parser.link_hrefs, f"{rel_path}: missing shared local CSS link")
        check(
            "https://clearbriefstudios.github.io/#services" in page_hrefs,
            f"{rel_path}: missing link back to services",
        )
        check(
            any(href.startswith("mailto:clearbrief.studios@proton.me") for href in page_hrefs),
            f"{rel_path}: missing contact mailto link",
        )
        check(
            spec["mailto_subject"] in page_hrefs,
            f"{rel_path}: missing service order mailto link",
        )
        check(
            "not a client result" in page_visible_lower,
            f"{rel_path}: missing honest client result disclaimer",
        )
        check(
            "published sample produced by clearbrief studios" in page_visible_lower,
            f"{rel_path}: missing published sample data source note",
        )
        for needed in spec["content"]:
            check(needed.lower() in page_visible_lower, f"{rel_path}: missing proof content: {needed}")
        for needed_href in spec.get("hrefs", []):
            check(needed_href in page_hrefs, f"{rel_path}: missing source link: {needed_href}")
        min_rows = spec.get("min_rows", 1)
        row_count = len(re.findall(r"<tr>", page_html, re.IGNORECASE))
        check(row_count >= min_rows, f"{rel_path}: expected at least {min_rows} table rows, found {row_count}")
        check(
            not any(slug in page_html.lower() for slug in REMOVED_TOOL_SLUGS),
            f"{rel_path}: unrelated utility link found on sample page",
        )

    # README description, tool list and house style.
    for pattern in FORBIDDEN_PLACEHOLDER_PATTERNS:
        check(
            not re.search(pattern, readme, re.IGNORECASE),
            f"disallowed placeholder text in README matches: {pattern}",
        )
    check(not writing_style_issues(readme), "house style issue in README: " + ", ".join(writing_style_issues(readme)))
    check("ClearBrief" in readme, "README must describe ClearBrief")
    check("https://clearbriefstudios.github.io/" in readme, "README must list the site home")
    check(multilingual_featured_url in readme, "README must list the multilingual editorial parity auditor page")
    check("Multilingual Editorial Parity Auditor" in readme, "README must name the multilingual editorial parity auditor")
    check(scenario_featured_url in readme, "README must list the source-cited scenario model auditor page")
    check("Source-Cited Scenario Model Auditor" in readme, "README must name the scenario model auditor")
    check(research_featured_url in readme, "README must list the research table evidence auditor page")
    check("Research Table Evidence and Conflict Auditor" in readme, "README must name the research table evidence auditor")
    check(new_featured_url in readme, "README must list the new featured DOCX auditor page")
    check(featured_url in readme, "README must list the featured verifier page")
    for sample_link in SAMPLE_LINKS:
        check(sample_link in readme, f"README must list sample page: {sample_link}")
    for slug in REMOVED_TOOL_SLUGS:
        check(slug not in readme.lower(), f"README still lists unrelated utility: {slug}")
    check(
        KOFI_COMMISSIONS_URL in readme,
        "README must list the Ko-fi commissions page",
    )
    check("ko-fi.com" in readme.lower(), "README must document the Ko-fi commission order link")

    if failures:
        print(f"FAIL {len(failures)} of {checks} checks failed")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print(f"PASS {checks} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
