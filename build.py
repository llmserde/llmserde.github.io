#!/usr/bin/env python3
"""Render this repository's site pages and the core documentation into a
static, locally link-checked site.

Site pages live in `source/`; documentation and RFCs stay in the core
repository and are read through Git objects at a pinned commit, never from a
working tree, so an edited or dirty core checkout cannot leak into a build.
"""
import argparse
import html
import hashlib
import json
import os
import posixpath
import subprocess
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
import re
import shutil
import tomllib
from datetime import date
from urllib.parse import unquote, urlsplit

import markdown

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_build"
SOURCE = ROOT / "source"
CORE_REPOSITORY = "llmserde/llmserde"
SITE_REPOSITORY = "llmserde/llmserde.github.io"
ORIGIN = "https://llmserde.org"
DESCRIPTION = "LLMSerde parses untrusted LLM output into typed objects with an audit report."
INDEXNOW_KEY = "ed30a5dcf580aaf6839a88d4b4543695"
CRAWLERS = ("*", "Googlebot", "Bingbot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot")
# Core paths of the pages this site publishes. `source/` holds the site
# pages; they keep the core-relative identity of the old `site/` directory so
# that their existing relative links into `../docs/` resolve unchanged. Their
# "View source" link, however, addresses this repository directly: the core
# revision pinned for documentation no longer carries a `site/` directory.
SITE_DIR = "site"
SITE_PAGES = {
    f"{SITE_DIR}/examples.md": "examples.html",
    f"{SITE_DIR}/index.md": "index.html",
    f"{SITE_DIR}/install.md": "install.html",
    f"{SITE_DIR}/ecosystem.md": "ecosystem.html",
    f"{SITE_DIR}/contact.md": "contact.html",
    f"{SITE_DIR}/valid-json-is-not-an-accepted-action.md": "valid-json-is-not-an-accepted-action.html",
    f"{SITE_DIR}/project.md": "project.html",
    f"{SITE_DIR}/use.md": "use.html",
    f"{SITE_DIR}/contract.md": "contract.html",
    f"{SITE_DIR}/implement.md": "implement.html",
    f"{SITE_DIR}/provider-contract.md": "provider-contract.html",
}
DOC_PAGES = {
    "docs/GETTING_STARTED.md": "getting-started.html",
    "docs/SUPPORT.md": "support.html",
    "docs/PROVIDER-COMPATIBILITY.md": "compatibility.html",
    "docs/PUBLIC-EVIDENCE.md": "evidence.html",
    "docs/ROADMAP.md": "roadmap.html",
    "docs/SCHEMA-GUARANTEES.md": "guarantees.html",
    "docs/CONTRIBUTING-SETUP.md": "contributing.html",
    "docs/LAUNCH.md": "launch.html",
    "docs/ACCEPTANCE-VERIFICATION.md": "acceptance-evidence.html",
    "docs/ARCHITECTURE.md": "architecture.html",
    "docs/REPRODUCE.md": "reproduce.html",
    "docs/rfcs/README.md": "rfcs/index.html",
}
NAV = [("Home", "index.html"), ("Install", "install.html"), ("Use", "use.html"), ("Integrate", "ecosystem.html"),
       ("The contract", "contract.html"), ("Implement", "implement.html"),
       ("Evidence", "evidence.html"), ("Project", "project.html"), ("Contact", "contact.html")]
# Audience or section label rendered above the title of core-owned pages; site
# pages carry their own eyebrow in their Markdown.
EYEBROWS = {
    "getting-started.html": "01 / Application authors · Guide",
    "guarantees.html": "The contract / Schema guarantees",
    "rfcs/index.html": "The contract / Decisions",
    "support.html": "02 / Integrators · Provider support",
    "compatibility.html": "Integrators / Provider evidence",
    "architecture.html": "02 / Integrators · Components",
    "reproduce.html": "03 / Implementers · Procedures",
    "evidence.html": "Evidence / Scope",
    "acceptance-evidence.html": "Evidence / Verification",
    "roadmap.html": "Project / Delivery",
    "launch.html": "Project / Release",
    "contributing.html": "Project / Contributor setup",
}
COPIED_ASSETS = ("style.css", "copy.js", "favicon.svg", "logo-llmserde.jpg",
                 "llms.txt", "llms-full.txt", "demo.css", "demo.js", "parser.wasm")
CORE_ASSETS = ("LICENSE-MIT", "LICENSE-APACHE")

# Local SVG paths from Simple Icons 16.0.0 (CC0). No third-party requests.
PROJECT_LINKS = """<span class="project-links">
<a href="https://github.com/llmserde" aria-label="LLMSerde on GitHub" title="GitHub"><svg aria-hidden="true" focusable="false" width="21" height="21" viewBox="0 0 24 24" fill="currentColor"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg></a>
<a href="https://llmserde.substack.com/" aria-label="LLMSerde on Substack" title="Substack"><svg aria-hidden="true" focusable="false" width="21" height="21" viewBox="0 0 24 24" fill="currentColor"><path d="M22.539 8.242H1.46V5.406h21.08v2.836zM1.46 10.812V24L12 18.11 22.54 24V10.812H1.46zM22.54 0H1.46v2.836h21.08V0z"/></svg></a>
</span>"""

# Set by configure(); a build never reads core state before it is pinned.
CORE = None
CORE_SHA = None
CORE_TREE = frozenset()
SOURCE_BASE = None
PAGES = {}
# Cached lazily by site_head(); this repository's HEAD does not move during a
# build, and every site page's source link must agree with SOURCE.json.
SITE_SHA = None


def git(root, *args, binary=False):
    result = subprocess.run(["git", "-C", str(root), *args], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout if binary else result.stdout.decode("utf-8").strip()


def default_core_sha(core):
    """Prefer the core checkout's `origin/main`; fall back to its HEAD."""
    try:
        return git(core, "rev-parse", "--verify", "--quiet", "origin/main")
    except subprocess.CalledProcessError:
        return "HEAD"


def site_status(root=None):
    """This repository's working-tree state, ignoring the build directory."""
    lines = git(root or ROOT, "status", "--porcelain", "--untracked-files=all").splitlines()
    return [line for line in lines if not line[3:].startswith("_build/")]


def site_head():
    """This repository's HEAD, the `site_source_sha` a build records."""
    global SITE_SHA
    if SITE_SHA is None:
        SITE_SHA = git(ROOT, "rev-parse", "HEAD")
    return SITE_SHA


def configure(core="../llmserde", sha=None):
    """Pin the core revision and enumerate the pages built from it."""
    global CORE, CORE_SHA, CORE_TREE, SOURCE_BASE, PAGES
    CORE = Path(core).resolve()
    CORE_SHA = git(CORE, "rev-parse", "--verify", sha or default_core_sha(CORE))
    if not re.fullmatch("[0-9a-f]{40}", CORE_SHA):
        raise ValueError("core revision did not resolve to a full commit hash")
    CORE_TREE = frozenset(git(CORE, "ls-tree", "-r", "--name-only", CORE_SHA).splitlines())
    SOURCE_BASE = f"https://github.com/{CORE_REPOSITORY}/blob/{CORE_SHA}/"
    rfcs = sorted(name for name in git(CORE, "ls-tree", "--name-only", CORE_SHA, "docs/rfcs/").splitlines()
                  if re.fullmatch(r"docs/rfcs/[0-9][^/]*\.md", name))
    PAGES = {**SITE_PAGES, **DOC_PAGES,
             **{name: f"rfcs/{PurePosixPath(name).stem}.html" for name in rfcs}}
    return CORE_SHA


def read_source(name):
    """Read one page: `site/` from this repository, everything else from core."""
    if name.startswith(SITE_DIR + "/"):
        return (SOURCE / PurePosixPath(name).name).read_bytes()
    if name not in CORE_TREE:
        raise ValueError(f"{name} is absent from core {CORE_SHA}")
    return git(CORE, "show", f"{CORE_SHA}:{name}", binary=True)


def public_project_links(text):
    """Update old GitHub links, clone examples and the RFC's site label at render time."""
    text = text.replace("llmserde-org/llmserde-org.github.io", SITE_REPOSITORY)
    return text.replace("https://github.com/llmserde-org/", "https://github.com/llmserde/")


def rewrite_link(match, source, destination):
    target = html.unescape(match[1])
    parts = urlsplit(target)
    # Core-owned absolute source links use the same identity as local docs.
    core_main = f"https://github.com/{CORE_REPOSITORY}/blob/main/"
    if target.startswith(core_main):
        return f'href="{html.escape(SOURCE_BASE + target[len(core_main):], quote=True)}"'
    if parts.scheme or parts.netloc or not parts.path or not parts.path.endswith((".md", ".json", ".log", ".py", ".lock")):
        return match[0]
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(parts.path)))
    if resolved in PAGES:
        target = os.path.relpath(PAGES[resolved], str(PurePosixPath(destination).parent))
    elif resolved in CORE_TREE:
        target = SOURCE_BASE + resolved
    else:
        raise ValueError(f"{source}: missing source target {parts.path}")
    if parts.fragment:
        target += "#" + parts.fragment
    return f'href="{html.escape(target, quote=True)}"'


def visible_rust_examples(text):
    """Render rustdoc's fence flags and hidden lines as ordinary Markdown."""
    def visible(match):
        lines = []
        for line in match[2].splitlines(keepends=True):
            stripped = line.lstrip()
            if stripped.startswith("##"):
                indent = line[:len(line) - len(stripped)]
                lines.append(indent + stripped[1:])
            elif stripped.startswith("# ") or stripped.strip() == "#":
                continue
            else:
                lines.append(line)
        opening = match[1].split(",", 1)[0].rstrip() + "\n"
        return opening + "".join(lines) + match[3]
    return re.sub(r"(^```rust[^\n]*\n)(.*?)(^```[ \t]*$)", visible, text, flags=re.M | re.S)


SCENARIOS = (
    ("clean", "Clean acceptance", ("clean",)),
    ("normalized", "Extraction and normalization", ("normalized",)),
    ("competing-candidates", "Competing candidates", ("competing_actions",)),
    ("duplicate-keys", "Duplicate keys", ("duplicate_identity",)),
    ("truncation", "Truncation: default refusal and explicit repair", ("incomplete", "repair")),
)
CASE_NOTES = {
    "clean": "One complete JSON value passes the recorded parsing checks. This fixture decodes a generic JSON value; no application type check runs.",
    "normalized": "Surrounding prose is extracted and the selected text is normalized. Original syntax fails, effective syntax passes, and the disposition remains accepted, not recovered.",
    "competing_actions": "The default policy refuses to choose between the two candidates. Selection fails before deserialization.",
    "duplicate_identity": "Original JSON syntax passes, but duplicate decoded names fail the value policy before map conversion. No value is returned.",
    "incomplete": "With repair disabled, the unfinished string is rejected. Unavailable selection and transformation details remain null.",
    "repair": "With repair explicitly enabled, the same input yields an accepted envelope with a recovered report disposition. This does not establish a completed model response.",
}
CASE_CLAUSES = {
    "clean": ("promise", "What acceptance establishes"),
    "normalized": ("inspect-the-evidence", "Normalization and recorded evidence"),
    "competing_actions": ("select-once-then-decode", "Select once, then decode"),
    "duplicate_identity": ("check-before-conversion", "Check before conversion"),
    "incomplete": ("recovery-and-consumer-boundaries", "Recovery is an explicit decision"),
    "repair": ("recovery-and-consumer-boundaries", "Recovery is an explicit decision"),
}
REVIEW_DATE = date(2026, 9, 20)  # Editorial review identity, not a build clock.


def contract_data():
    cases = json.loads(read_source("contract/acceptance-cases.json"))
    expected = json.loads(read_source("contract/expected-envelopes.json"))
    by_id = {case["id"]: case for case in cases}
    if len(by_id) != len(cases) or set(by_id) != set(expected):
        raise ValueError("contract case identities are not unique and complete")
    schema = json.loads(read_source("contract/acceptance-report.schema.json"))
    version = schema["$defs"]["report"]["properties"]["contract_version"]["const"]
    for key, case in by_id.items():
        envelope = expected[key]
        if envelope["status"] != case["status"] or envelope["report"]["contract_version"] != version:
            raise ValueError(f"contract expectation mismatch: {key}")
        policy = envelope["report"]["policy"]
        if (policy["repair_truncated"] != case.get("repair", False)
                or policy["salvage_nested"] != case.get("salvage", False)
                or policy["candidate_selection"] != case.get("selection", "reject_ambiguous")):
            raise ValueError(f"contract configuration mismatch: {key}")
    return by_id, expected, version


def code_block(value, *, raw=False, kind="data"):
    text = value if raw else json.dumps(value, ensure_ascii=False, indent=2)
    return f'<pre class="{kind}" tabindex="0"><code>{html.escape(text)}</code></pre>'


def report_rows(report, compact=False):
    checks = report["checks"]
    names = ("effective_syntax", "schema") if compact else tuple(checks)
    rows = [("checks." + name, checks[name]) for name in names]
    rows += [("preservation.status", report["preservation"]["status"]),
             ("provider.status", report["provider"]["status"])]
    return '<dl class="check-list">' + ''.join(
        f'<div><dt><code>{html.escape(name)}</code></dt><dd><code>{html.escape(value)}</code></dd></div>'
        for name, value in rows) + '</dl>'


def fixture_panel(key, case, envelope, compact=False):
    report = envelope["report"]
    outcome = envelope["status"]
    result = envelope["value"] if outcome == "accepted" else envelope["error"]
    label = "Returned value" if outcome == "accepted" else "Rejection · no value returned"
    config = report["policy"]
    input_block = '<div><p class="field-label">Raw input</p>' + code_block(case['raw'], raw=True, kind='raw-input') + '</div>'
    result_block = f'<div><p class="field-label">{label}</p>' + code_block(result, kind='returned-value') + '</div>'
    if compact:
        presentation = '<div class="io-grid">' + input_block + result_block + '</div>'
    else:
        selected_policy = {name: config[name] for name in (
            "profile", "candidate_selection", "repair_truncated", "salvage_nested", "json5_fallback")}
        presentation = ('<div class="io-grid">' + input_block
            + '<div><p class="field-label">Configuration · policy excerpt</p>'
            + code_block(selected_policy, kind='policy-excerpt') + '</div></div>'
            + '<details><summary>Complete configuration · including resource limits</summary>'
            + code_block(config, kind='full-policy') + '</details>' + result_block)
    operations = report["transformations"]
    excerpt = {name: report[name] for name in ("disposition", "outcome", "selection", "transformations")}
    clause = ''
    if not compact and key in CASE_CLAUSES:
        anchor, title = CASE_CLAUSES[key]
        clause = f'<p class="source">Contract: <a href="rfcs/0004-acceptance-report.html#{anchor}">{html.escape(title)}</a></p>'
    return f'''<div class="fixture" data-case="{html.escape(key, quote=True)}">
<p class="eyebrow">Reference fixture / expected report · <code>{html.escape(key)}</code></p>
{'' if compact else '<p class="case-note">' + html.escape(CASE_NOTES.get(key, '')) + '</p>'}
{presentation}<p class="outcome">Envelope status: <code>{html.escape(outcome)}</code> · Report disposition: <code>{html.escape(report['disposition'])}</code></p>
<p class="field-label">Recorded checks{' · excerpt' if compact else ''}</p>{report_rows(report, compact)}
<details><summary>Report excerpt · selection and observed stages</summary>{code_block(excerpt)}
<p>Spans are zero-based, half-open UTF-8 byte offsets, not character indices. Normalization records a stage, not each edited character. Coverage: <code>{html.escape(operations['coverage'])}</code>.</p></details>
<details><summary>{'View the full acceptance report' if compact else 'Complete reference envelope'}</summary>{code_block(envelope, kind='raw-envelope')}</details>
<aside class="limits"><strong>Not established</strong><p>Acceptance does not establish factual truth, intended meaning, exact preservation, provider completion, authorization or permission to execute a tool. Schema and application rules require separate checks.</p></aside>
{clause}
</div>'''


def example_content(compact=False):
    cases, expected, _ = contract_data()
    if compact:
        return fixture_panel("competing_actions", cases["competing_actions"], expected["competing_actions"], True)
    nav = '<nav class="case-nav" aria-label="Example scenarios">' + ''.join(
        f'<a href="#{anchor}">{i:02} / {html.escape(title)}</a>'
        for i, (anchor, title, _) in enumerate(SCENARIOS, 1)) + '</nav>'
    sections = []
    for anchor, title, keys in SCENARIOS:
        panels = ''.join(fixture_panel(key, cases[key], expected[key]) for key in keys)
        sections.append(f'<section class="scenario" aria-labelledby="{anchor}"><h2 id="{anchor}">{html.escape(title)} <a class="permalink" href="#{anchor}" aria-label="Link to {html.escape(title)}">#</a></h2>{panels}</section>')
    sources = ' · '.join(f'<a href="{SOURCE_BASE}contract/{name}">{label}</a>' for name, label in (
        ("acceptance-cases.json", "Inputs"), ("expected-envelopes.json", "Expected envelopes"),
        ("acceptance-report.schema.json", "Envelope schema")))
    return nav + ''.join(sections) + f'<p class="source">Pinned fixture sources: {sources}<br>Core <code>{CORE_SHA}</code></p>'


def rfc_directory():
    groups = (("How does a value reach my application?", ("0004", "0001")),
              ("What can I check for myself?", ("0002", "0003")),
              ("Where could I take this next?", ("0005", "0006")))
    output = '<section class="reading-guide" aria-label="RFC reading guide"><p class="eyebrow">The decisions behind the API</p><p>You have seen a typed value reach application code. These notes explain the choices behind that boundary and the directions still open. Start with <a href="../examples.html">an input and its report</a>, or follow a question below.</p><p class="caption">These are project decisions and proposals, not IETF RFCs or certification. Source status is shown with each document; a proposal is not a shipped API.</p>'
    for question, numbers in groups:
        output += '<h2>' + question + '</h2><ul class="document-list">'
        for number in numbers:
            source = next(p for p in PAGES if p.startswith(f'docs/rfcs/{number}-'))
            text = read_source(source).decode()
            title = text.splitlines()[0].removeprefix('# ')
            status = next((line for line in text.splitlines() if re.match(r'(?:- )?Status:', line)), 'Status: not recorded')
            status = status.removeprefix("- ").split(". ", 1)[0]
            chronology = (f'<p><strong>Chronology unresolved:</strong> the source records acceptance after the {REVIEW_DATE.isoformat()} editorial review. That date is not an established past event.</p>'
                          if future_acceptance_dates(text) else '')
            output += f'<li><a href="{PurePosixPath(PAGES[source]).name}">{html.escape(title)}</a><div class="source-status">{chronology}{markdown.markdown(status)}</div></li>'
        output += '</ul>'
    return output + '</section>'


def future_acceptance_dates(text):
    """Compare decision records with the explicit editorial review, never today."""
    records = [line for line in text.splitlines()
               if re.match(r'(?:- )?(?:Accepted:|Status:\s*accepted\b)', line, re.I)]
    dates = set(re.findall(r'\b\d{4}-\d{2}-\d{2}\b', '\n'.join(records)))
    return sorted(value for value in dates if date.fromisoformat(value) > REVIEW_DATE)


def chronology_notice(source, text):
    sources = (sorted(path for path in PAGES
                      if re.match(r'docs/rfcs/\d{4}-.*\.md$', path))
               if source == 'docs/rfcs/README.md' else [source])
    findings = []
    for path in sources:
        dates = future_acceptance_dates(text if path == source else read_source(path).decode())
        if dates:
            findings.append(f'<li><a href="{SOURCE_BASE}{path}">{html.escape(PurePosixPath(path).stem)}</a>: '
                            + ', '.join(f'<code>{value}</code>' for value in dates) + '</li>')
    if not findings:
        return ''
    return ('<aside class="limits chronology"><strong>Chronology unresolved</strong>'
            f'<p>Editorial review date: <code>{REVIEW_DATE.isoformat()}</code>. '
            f'At pinned core <code>{CORE_SHA}</code>, these acceptance records are future-dated '
            'relative to that review and require maintainer clarification. Source wording is unchanged; '
            'the passage of time does not establish a maintainer decision.</p><ul>'
            + ''.join(findings) + '</ul></aside>')


def document_metadata(source, text):
    _, _, contract_version = contract_data()
    package = tomllib.loads(read_source("Cargo.toml").decode())["package"]["version"]
    status = next((line.removeprefix('- ') for line in text.splitlines()
                   if re.match(r'(?:- )?Status:', line)), None)
    metadata = f'<details class="document-meta"><summary>Source identity · core {html.escape(package)} · {html.escape(contract_version)}</summary><p>Core package <code>{html.escape(package)}</code> · Report contract <code>{html.escape(contract_version)}</code></p><p>Source <a href="{SOURCE_BASE}{source}"><code>{CORE_SHA[:12]}</code></a> · package availability is a separate <a href="../launch.html">release check</a>.</p></details>'
    if status:
        metadata = '<div class="source-status" aria-label="RFC status from source">' + markdown.markdown(status.split(". ", 1)[0]) + '</div>' + metadata
    return metadata + chronology_notice(source, text)


def canonical_url(destination):
    return ORIGIN + "/" + ("" if destination == "index.html" else destination)


def project_metadata():
    repository = f"https://github.com/{CORE_REPOSITORY}"
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareSourceCode",
        "@id": ORIGIN + "/#software",
        "name": "LLMSerde",
        "url": ORIGIN,
        "description": DESCRIPTION,
        "codeRepository": repository,
        "license": [ORIGIN + "/LICENSE-MIT", ORIGIN + "/LICENSE-APACHE"],
        "usageInfo": repository + "#license",
        "programmingLanguage": ["Rust", "Python", "TypeScript"],
        "sameAs": [repository, "https://crates.io/crates/llmserde",
                   "https://pypi.org/project/llmserde/", "https://www.npmjs.com/package/llmserde"],
    }
    # Keep JSON valid while preventing an accidental HTML script terminator.
    website = {"@context": "https://schema.org", "@type": "WebSite",
               "name": "LLMSerde", "url": canonical_url("index.html")}
    scripts = []
    for entity in (data, website):
        payload = json.dumps(entity, indent=2).replace("<", r"\u003c")
        scripts.append(f'<script type="application/ld+json">{payload}</script>')
    return "\n".join(scripts)


# Keep search and link previews descriptive even when the visible heading
# is conversational. Each new destination needs its own title and summary.
PAGE_METADATA = {
    "index.html": ("LLMSerde – Parse JSON from LLMs in Rust, Python and Node.js", DESCRIPTION),
    "install.html": (
        "Install LLMSerde with Cargo, pip, npm or APT",
        "Install the Rust crates, Python package, Node.js bindings or Debian CLI. Check platform support and try the parser offline."),
    "getting-started.html": (
        "Rust, Python and TypeScript quickstarts · LLMSerde",
        "Parse JSON from an LLM reply into a Rust struct, a Python dataclass or a runtime-checked TypeScript object. Inspect the result in the CLI."),
    "use.html": (
        "Parse an LLM reply into a typed object · LLMSerde",
        "Run the Rust ticket example on captured text. Compare a typed result, a wrong field type and two competing objects without calling a model."),
    "examples.html": (
        "LLM JSON parsing examples and rejection reports · LLMSerde",
        "Compare input text with acceptance reports for clean JSON, normalization, competing objects, duplicate keys and opt-in recovery."),
    "ecosystem.html": (
        "Parser, schema tools and provider libraries · LLMSerde",
        "Choose Rust crates for typed parsing, JSON Schema, provider codecs or HTTP transport. See which APIs Python and Node.js expose."),
    "provider-contract.html": (
        "Test one Rust validation rule across five LLM providers · LLMSerde",
        "Replay synthetic replies through OpenAI, Anthropic, Mistral, Ollama and vLLM adapters. Use the same Rust type, JSON Schema and business rule."),
    "valid-json-is-not-an-accepted-action.html": (
        "Validate MCP tool arguments before dispatch in Rust · LLMSerde",
        "Follow a proposed tool call through JSON parsing, schema validation and a host decision. Run the offline Rust example and replay its checks."),
    "contract.html": (
        "LLMSerde parsing contract and acceptance reports",
        "Read the acceptance-report/0.1 contract, learn what each check establishes and find the RFCs, JSON Schema and reference cases."),
    "implement.html": (
        "Test an LLM parser with shared fixtures · LLMSerde",
        "Implement the acceptance envelope, compare decisions on captured replies and replay provider fixtures against your own decoder."),
    "compatibility.html": (
        "LLM provider compatibility matrix · LLMSerde",
        "Look up codecs and client profiles by provider and endpoint. See which behaviors have fixture, SDK or deployment evidence and what still needs testing."),
    "support.html": (
        "Provider support policy and protocol coverage · LLMSerde",
        "Learn how LLMSerde defines support for provider endpoints, streaming and tool calls, and which deployment checks a new integration needs."),
    "project.html": (
        "About LLMSerde and its open source libraries",
        "Explore the project’s design, licensing and approach to sharing parsing rules across languages while keeping application policy in your code."),
    "contact.html": (
        "Contact LLMSerde and report security issues",
        "Find the project email for questions and contributions, and the private channel for reporting a suspected vulnerability."),
    "evidence.html": (
        "Test evidence for LLM parsing and provider support · LLMSerde",
        "Trace project claims to test results and source revisions. Compare the scope of offline replay, package checks and live provider tests."),
    "acceptance-evidence.html": (
        "Acceptance report verification results · LLMSerde",
        "Inspect the tested revisions, acceptance cases and local Qwen check for version 0.1.0, including the limits of each result."),
    "architecture.html": (
        "Rust crate architecture and dependencies · LLMSerde",
        "Follow the dependency graph from the core parser to typed helpers, schema tools, provider adapters and the optional HTTP client."),
    "guarantees.html": (
        "JSON Schema validation and provider constraints · LLMSerde",
        "Compare the original application schema with its provider projection. See how generation constraints, validation and application rules differ."),
    "contributing.html": (
        "Build and test LLMSerde from source",
        "Set up sibling repositories and build the CLI, Rust libraries and language bindings from source with the correct local dependencies."),
    "launch.html": (
        "LLMSerde release status and package verification",
        "Check release versions, package availability, installation evidence and the provider scope of the initial public release."),
    "roadmap.html": (
        "LLMSerde roadmap and integration priorities",
        "Review what ships in 0.1.0, which integrations are planned and how to contribute examples or evidence for future releases."),
    "reproduce.html": (
        "Reproduce LLM parsing and MCP checks · LLMSerde",
        "Follow the commands to replay captured model replies, the AirLLM receiving example and the Rust MCP host recipe."),
    "rfcs/index.html": (
        "LLMSerde RFCs and design decisions",
        "Browse accepted decisions and draft proposals for typed parsing, acceptance reports, provider protocols, MCP and language bindings."),
    "rfcs/0000-template.html": (
        "RFC proposal template for LLMSerde contributors",
        "Use this template to describe a problem, proposed change, compatibility impact, alternatives and open questions for an LLMSerde RFC."),
    "rfcs/0001-approximations-are-opt-in.html": (
        "RFC 0001 · Opt-in approximations and reporting · LLMSerde",
        "Learn why repairing truncated JSON and salvaging nested values require separate opt-ins, and how the parser reports each operation."),
    "rfcs/0002-fixtures-come-from-vendors.html": (
        "RFC 0002 · Provider fixtures from vendor contracts · LLMSerde",
        "Learn how to source expected provider behavior independently of the adapter being tested and record the origin of each fixture."),
    "rfcs/0003-launch-scope-and-responses-transport.html": (
        "RFC 0003 · Native OpenAI Responses transport · LLMSerde",
        "Review the initial provider scope and the decision to support the OpenAI Responses protocol in the Rust HTTP client and CLI."),
    "rfcs/0004-acceptance-report.html": (
        "RFC 0004 · LLMSerde acceptance report specification",
        "Inspect the acceptance-report/0.1 fields for candidate selection, transformations, checks, rejection and recovery."),
    "rfcs/0005-mcp-acceptance-boundary.html": (
        "Draft RFC 0005 · MCP host validation of model output · LLMSerde",
        "Review a proposed division of responsibility between the parser and the MCP host, with an offline Rust example and open questions."),
    "rfcs/0006-typed-admission-across-languages.html": (
        "Draft RFC 0006 · A proposed C ABI for LLMSerde",
        "Review the proposal for sharing parsing decisions across languages, its constraints and the feedback needed from potential binding authors."),
}


def demo_data():
    """Package the pinned core fixtures without computing results in the demo."""
    cases, expected, _ = contract_data()
    payload = {"cases": list(cases.values()), "expected": expected}
    return (json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()


def demo_markup(text):
    # The editor starts with a rejection. The batch walkthrough shows an acceptance.
    record = json.loads(read_source("site/batch-example.json"))
    result = read_source("site/review-result.json").decode().strip()
    return (text.replace("<!-- DEMO_RESULT -->", html.escape(result, quote=False))
            .replace("<!-- BATCH_RESULT -->", json.dumps(record, indent=2)))


def render(source, destination):
    text = read_source(source).decode("utf-8")
    if destination == "index.html":
        text = demo_markup(text)
    page_title, description = PAGE_METADATA[destination]
    extensions = ["fenced_code", "tables", "toc"]
    install = destination == "install.html"
    if install:
        extensions.extend(["attr_list", "md_in_html"])
    renderer = markdown.Markdown(extensions=extensions)
    content = renderer.convert(visible_rust_examples(text))
    if destination == "index.html":
        # Retain the Markdown title/anchor, inside the shared two-column hero.
        title_match = re.match(r'(<h1\b[^>]*>.*?</h1>)', content, re.S)
        if not title_match or content.count('<!-- HERO_TITLE -->') != 1:
            raise ValueError('homepage needs one title and one HERO_TITLE slot')
        content = content[title_match.end():].replace('<!-- HERO_TITLE -->', title_match[1])
    else:
        # Show the eyebrow before the heading, as on core pages.
        content = re.sub(r'^(<h1\b[^>]*>.*?</h1>)\s*(<p class="eyebrow">.*?</p>)',
                         r'\2\1', content, count=1, flags=re.S)
    def heading(match):
        level, anchor, words = match.groups()
        # The whole title is the permalink. Do not nest links if a source
        # heading already contains one; retain that title and its stable ID.
        if '<a ' in words:
            return match[0]
        return f'<h{level} id="{anchor}"><a class="heading-link" href="#{anchor}" title="Link to this section">{words}</a></h{level}>'
    # The homepage reads as an introduction, without section-link chrome.
    # Its original IDs remain available for direct links and old bookmarks.
    if destination != 'index.html':
        content = re.sub(r'<h([2-6]) id="([^"]+)">(.*?)</h\1>', heading, content, flags=re.S)
    if source.startswith('docs/rfcs/'):
        # An editorial label outside the clause; the canonical words stay intact.
        content = re.sub(r'<p>(.*?)</p>', lambda m: (
            '<div class="normative"><span class="field-label">Normative clause</span>' + m[0] + '</div>'
            if re.search(r'\b(?:MUST|MUST NOT|SHALL|SHALL NOT)\b', m[1]) else m[0]), content, flags=re.S)
        metadata = document_metadata(source, text)
        guide = rfc_directory() if source.endswith('README.md') else ''
        content = re.sub(r'(</h1>)', lambda m: m[0] + guide + metadata, content, count=1)
        content += '<nav class="related" aria-label="Related documents"><a href="index.html">All project RFCs</a><a href="../examples.html">Inspect reference examples</a><a href="../reproduce.html">Reproduce or challenge evidence</a></nav>'
    if destination in EYEBROWS:
        content = re.sub(r'(<h1\b)', lambda m: f'<p class="eyebrow">{html.escape(EYEBROWS[destination])}</p>' + m[0], content, count=1)
    if destination not in ('index.html', 'examples.html'):
        # Long documents get a sticky "On this page" column; short ones a single column.
        sections = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', content, re.S)
        if len(sections) >= 3:
            items = ''.join(f'<li><a href="#{anchor}">{re.sub("<[^>]+>", "", words)}</a></li>' for anchor, words in sections)
            toc = f'<nav class="toc" aria-label="On this page"><p>On this page</p><ol>{items}</ol></nav>'
            intro = ""
            if install:
                # Keep the shared two-column grid valid even with a cached
                # stylesheet. Only the navigation and body belong inside it.
                lead, first, rest = content.partition('<h2 id="')
                intro = f'<header class="doc-intro">{lead}</header>'
                content = first + rest
            content = f'<div class="doc-layout">{toc}<div class="doc-body">{content}</div></div>'
            if intro:
                content = f'<div class="install-layout">{intro}{content}</div>'
        else:
            content = f'<div class="doc-single">{content}</div>'
    if '<!-- CORE_IDENTITY -->' in content:
        _, _, contract_version = contract_data()
        package = tomllib.loads(read_source("Cargo.toml").decode())["package"]["version"]
        content = content.replace('<!-- CORE_IDENTITY -->', f'<p class="digest">Core revision <a href="https://github.com/{CORE_REPOSITORY}/tree/{CORE_SHA}"><code>{CORE_SHA}</code></a> · package <code>{html.escape(package)}</code> · report contract <code>{html.escape(contract_version)}</code> · corpus format <code>v1</code>. The revisions each package was validated against are pinned in every repository\'s <code>release/manifest.json</code>.</p>')
    if '<!-- HOME_FIXTURE -->' in content:
        content = content.replace('<!-- HOME_FIXTURE -->', example_content(True))
    if '<!-- FIXTURE_EXPLORER -->' in content:
        content = content.replace('<!-- FIXTURE_EXPLORER -->', example_content())
    content = public_project_links(content)
    content = re.sub(r'href="([^"]+)"', lambda m: rewrite_link(m, source, destination), content)
    # Only Markdown tables need this wrapper. Hand-styled tables manage their own layout.
    content = re.sub(r"<table>.*?</table>",
                     r'<div class="table-scroll" tabindex="0" role="region" aria-label="Reference table">\g<0></div>',
                     content, flags=re.S)
    # Long code samples remain keyboard-scrollable without a browser script.
    content = re.sub(r'<pre(?![^>]*\btabindex=)([^>]*)>', r'<pre\1 tabindex="0">', content)
    prefix = "../" if "/" in destination else ""
    css_version = hashlib.sha256((SOURCE / "style.css").read_bytes()).hexdigest()[:16]
    body_class = ' class="home"' if destination == "index.html" else (' class="notebook"' if destination == 'examples.html' else ' class="document-page"')
    main_class = ' class="home-page"' if destination == "index.html" else ''
    script = project_metadata() if destination == "index.html" else ""
    if install:
        main_class = ' class="install-page"'
    if install or destination == "index.html":
        script += '<script src="copy.js" defer></script>'
    if destination == "index.html":
        css = hashlib.sha256((SOURCE / "demo.css").read_bytes()).hexdigest()[:16]
        js = hashlib.sha256((SOURCE / "demo.js").read_bytes()).hexdigest()[:16]
        wasm = hashlib.sha256((SOURCE / "parser.wasm").read_bytes()).hexdigest()
        cases = hashlib.sha256(demo_data()).hexdigest()
        script += (f'<link rel="stylesheet" href="demo.css?v={css}">'
                   f'<script src="demo.js?v={js}" data-wasm="{wasm}" data-cases="{cases}" defer></script>')
    canonical = html.escape(canonical_url(destination), quote=True)
    home = prefix or "./"
    nav = "\n".join(
        f'<a href="{home if url == "index.html" else prefix + url}"'
        + (' aria-current="page"' if url == destination else '') + f'>{label}</a>'
        for label, url in NAV
    )
    if source in SITE_PAGES:
        source_url = (f"https://github.com/{SITE_REPOSITORY}/blob/{site_head()}/"
                       f"source/{PurePosixPath(source).name}")
    else:
        source_url = SOURCE_BASE + source
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page_title)}</title>
<meta name="description" content="{html.escape(description, quote=True)}">
<link rel="canonical" href="{canonical}">
<meta property="og:site_name" content="LLMSerde"><meta property="og:url" content="{canonical}">
<meta property="og:type" content="website"><meta property="og:title" content="{html.escape(page_title)}">
<meta property="og:description" content="{html.escape(description, quote=True)}">
<meta property="og:image" content="https://llmserde.org/logo-llmserde.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1408"><meta property="og:image:height" content="768">
<meta property="og:image:alt" content="LLMSerde logo with colored lines passing through a gear into braces">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{html.escape(page_title)}">
<meta name="twitter:description" content="{html.escape(description, quote=True)}"><meta name="twitter:image" content="https://llmserde.org/logo-llmserde.jpg">
<meta name="twitter:image:alt" content="LLMSerde logo with colored lines passing through a gear into braces">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="{prefix}style.css?v={css_version}">{script}</head>
<body{body_class}><a class="skip-link" href="#main">Skip to content</a>
<header class="masthead">
<a class="brand" href="{home}"><span class="brand-mark"><img src="{prefix}logo-llmserde.jpg" alt="" width="1408" height="768"></span>LLMSerde</a>
<span class="edition">A field guide to model output</span>
{PROJECT_LINKS}
</header>
<nav class="site-nav" aria-label="Site">{nav}</nav>
<main id="main"{main_class} tabindex="-1">{content}<p class="source">Maintained with the code. <a href="{source_url}">View source ↗</a></p></main>
<footer><p>The model proposes. The application owns its contract.</p><p><a href="{prefix}project.html">Project</a> · <a href="https://github.com/{CORE_REPOSITORY}">Source</a> · <a href="{prefix}contact.html">Contact &amp; security</a> · MIT OR Apache-2.0</p></footer>
</body></html>'''


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links, self.ids = [], set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag in ("a", "link") and "href" in attrs:
            self.links.append(attrs["href"])
        if tag == "script" and "src" in attrs:
            self.links.append(attrs["src"])


def check_links():
    pages = {p.resolve(): Links(p.read_text()) for p in OUT.rglob("*.html")}
    for path, page in pages.items():
        for link in page.links:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                continue
            target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
            if parts.path.endswith("/"):
                target = (target / "index.html").resolve()
            if not target.is_relative_to(OUT) or not target.is_file():
                raise ValueError(f"{path}: broken local link {link}")
            if parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].ids:
                raise ValueError(f"{path}: missing anchor {link}")


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for source, destination in PAGES.items():
        target = OUT / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(source, destination), encoding="utf-8")
    (OUT / "demo-data.json").write_bytes(demo_data())
    for name in COPIED_ASSETS:
        shutil.copyfile(SOURCE / name, OUT / name)
    for name in CORE_ASSETS:
        (OUT / name).write_bytes(read_source(name))
    (OUT / ".nojekyll").touch()
    (OUT / "CNAME").write_text("llmserde.org\n")
    # Fixed input/output allowlist: the pinned core objects and `source/` only.
    # No sibling repository, private workspace or core working tree is read.
    dirty = bool(site_status())
    provenance = {"source_repository": CORE_REPOSITORY, "source_sha": CORE_SHA,
                  "source_dirty": dirty, "site_source_sha": site_head(),
                  "domain": "llmserde.org",
                  "mail_status": "maintainer_confirmed"}
    (OUT / "SOURCE.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    # The APT repository publishes its own canonical page under this domain.
    urls = [canonical_url(page) for page in (*PAGES.values(), "apt/")]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"<url><loc>{html.escape(url)}</loc></url>\n" for url in urls) + "</urlset>\n", encoding="utf-8")
    rules = "".join(f"User-agent: {agent}\nAllow: /\n\n" for agent in CRAWLERS)
    (OUT / "robots.txt").write_text(rules + f"Sitemap: {ORIGIN}/sitemap.xml\n", encoding="utf-8")
    (OUT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    files = {path.relative_to(OUT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
             for path in sorted(OUT.rglob("*")) if path.is_file()}
    (OUT / "build-manifest.json").write_text(json.dumps({**provenance, "files": files}, indent=2) + "\n", encoding="utf-8")
    check_links()
    return provenance


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", default="../llmserde", help="core checkout to read documentation objects from")
    parser.add_argument("--core-sha", default=None, help="core revision to pin (default: its origin/main, else HEAD)")
    args = parser.parse_args()
    configure(args.core, args.core_sha)
    provenance = build()
    print(f"Built {len(PAGES)} pages from core {provenance['source_sha']}; "
          f"all local links and anchors resolve: {OUT}")
