# llmserde.org · organisation reference site

LLMSerde parses untrusted LLM output into typed objects with an audit report.

## Try LLMSerde

Pick one install command for your project. The [installation guide](https://llmserde.org/install.html)
also covers CLI packages and supported platforms.

```sh
cargo add 'llmserde-typed@=0.1.0'
python -m pip install llmserde==0.1.0
npm install --save-exact llmserde@0.1.0
```

With the Python package installed, run this example offline.

```python
import llmserde

reply = 'Ticket {"kind":"bug",}'
result = llmserde.parse_with_report(reply)
assert result["status"] == "accepted"
assert result["value"]["kind"] == "bug"
print(result["report"]["transformations"])
conflict = reply + ' {"kind":"feature"}'
rejected = llmserde.parse_with_report(conflict)
assert rejected["error"]["code"] == "ambiguous_candidates"
```

## Site sources

This repository owns the llmserde.org website, including its site pages, the
renderer that builds them, the exporter that publishes a verified build, and
the generated HTML/CSS served by GitHub Pages from the repository root.

The specification does not live here. `docs/` and `docs/rfcs/` stay in
[`llmserde/llmserde`](https://github.com/llmserde/llmserde) and are read
from Git objects at a pinned commit, never from a working tree, so an edited or
dirty core checkout cannot reach a published page. Correct a documentation or
RFC page in the core repository and rebuild here. Uncommitted or personal
workspaces are never a build input.

| Path | Owner |
| --- | --- |
| `source/*.md`, `source/llms*.txt`, `source/style.css`, `source/copy.js`, `source/favicon.svg`, `source/social-preview.png`, `source/logo-llmserde.jpg` | this repository |
| `build.py`, `export.py`, `tests/`, `requirements.txt`, this README | this repository |
| `*.html`, `rfcs/*.html`, `style.css`, `copy.js`, `sitemap.xml`, `robots.txt`, `llms.txt`, `llms-full.txt`, the public IndexNow key file `ed30a5dcf580aaf6839a88d4b4543695.txt`, `CNAME`, `.nojekyll`, `favicon.svg`, `social-preview.png`, `logo-llmserde.jpg`, `LICENSE-*`, `SOURCE.json`, `build-manifest.json` | generated output — do not edit by hand |
| `docs/**`, `docs/rfcs/**`, the licences | `llmserde/llmserde` |

`SOURCE.json` and `build-manifest.json` record the core revision the pages were
rendered from (`source_sha`), the commit of this repository they were built at
(`site_source_sha`), this repository's cleanliness (`source_dirty`) and a
SHA-256 for every published file. Because `site_source_sha` is this
repository's `HEAD` at build time, a rebuild after a publishing commit reports
the newer commit: the two identity files then differ even when no page does.

The header uses GitHub and Substack paths from [Simple Icons 16.0.0](https://github.com/simple-icons/simple-icons/tree/16.0.0/icons) under [CC0](https://github.com/simple-icons/simple-icons/blob/16.0.0/LICENSE.md). The project logo is served locally for both the masthead and link previews.

## Preview

```bash
python3 -m http.server 8000 --directory .
```

Open http://localhost:8000. All instructions work without JavaScript.
The homepage and installation page use a local script for optional Copy buttons on commands.
It writes to the clipboard only when a reader clicks a button. No account,
model endpoint, analytics, web fonts or hosted llmserde service are required.

## Update from the source

Clone the public site and core as siblings. Keep the site directory name
`llmserde.github.io`. The exporter checks this name and refuses to write
outside the site checkout. Use Python 3.11 or later and create the virtual
environment outside both repositories.

```bash
git clone https://github.com/llmserde/llmserde.github.io.git
git clone https://github.com/llmserde/llmserde.git
python3 -m venv .site-venv
. .site-venv/bin/activate
cd llmserde.github.io
python3 -m pip install --require-hashes -r requirements.txt
```

To reproduce the published documentation from a clean site checkout, use
the exact core revision recorded in `SOURCE.json`. To update it, substitute
the full SHA of the reviewed public core commit.

```bash
core_sha=$(python3 -c 'import json; print(json.load(open("SOURCE.json"))["source_sha"])')
python3 build.py --core ../llmserde --core-sha "$core_sha"
python3 export.py
python3 -m unittest discover tests
```

The optional browser check uses Node.js, Playwright and Chromium.
After building, run `node tests/verify_install_layout.cjs` to check the desktop
columns and mobile reading order with both current and shared styles. Set
`CHROMIUM` to use a system browser. Pass an installation page URL as the first
argument to test a deployment. Run `node tests/verify_home.cjs` to check the
homepage with and without JavaScript, or pass the deployed homepage URL.

The renderer adds SoftwareSourceCode and WebSite JSON-LD to the homepage.
Each published page needs a title and summary in `PAGE_METADATA` in
`build.py`. These also supply Open Graph and Twitter previews. Every page has
one canonical URL, which also appears in the sitemap. The signed APT repository
publishes its own index at `/apt/`. The language quickstarts share
`/getting-started.html` and use fragment links for navigation. The public
IndexNow key lets search engines verify notifications for this domain. Building
and exporting the site never sends a notification.

`build.py` renders into `_build/`: `--core` is the core checkout to read from
(default `../llmserde`) and `--core-sha` the revision to pin (default that
checkout's `origin/main`, else its `HEAD`). It checks every local link and
anchor, and records the resolved full core hash. `export.py` verifies source
identity, cleanliness and every file hash, then replaces the published tree in
this repository root. It refuses unexpected files, unsafe destinations,
unmanaged destination content, a build made before a committed change to
`source/` or the tooling, and a dirty working tree — commit reviewed source
changes before exporting, because a dirty build cannot become an identified
distribution. Inspect the resulting Git diff, commit and push only the approved
site changes. No automatic cross-repository publisher, network access or
authentication token is involved.

Site pages retain the logical link base `site/<page>.md` so their relative links
into `../docs/` resolve. Their "View source" links point to this repository's
recorded `site_source_sha`; documentation and fixtures point to the pinned
core `source_sha`. No obsolete core/site directory is read.

The provider compatibility board is a core documentation snapshot. To refresh
it, run `python3 scripts/sync-provider-board.py --write` in core and review
the diff. Running the same command without `--write` checks it against the
provider Git object selected by core's release manifest. The website build
reads only the committed core page and requires no provider checkout or network.

The homepage opens with install commands and a comparison of the language
surfaces. It shows the ambiguous reply and rejection directly. Readers can
expand the reference envelope to see the full acceptance report.
An issue-triage assistant makes the result concrete: an illustrative reply with
prose and a trailing comma becomes the application's `Triage` object. Extraction
and normalization are visible beside it. `source/use.md` previews the outcomes
before setup and offers language choices before the Rust walkthrough. Its
complete local-source program asserts the accepted conversion, a type refusal
and an ambiguity refusal; `tests/verify_triage.py` executes both Rust snippets
and additional controls against identified checkouts.
This is a parser demonstration, not a model-classification accuracy claim.
The comparison distinguishes generation constraints, object validation and
call/retry orchestration without claiming that typed output is unique to
LLMSerde. Its links are primary documentation. The 26 September reader-journey
review favors a small test readers can adapt, with input/version/policy/decoder
identity and privacy cautions for a reproducible case. No market-demand,
conversion-rate or viral-growth claim follows from this presentation.

The 14 October refinement puts named Anthropic Python, BAML and json_repair
responsibilities on the Use page, after the runnable example. These are dated
documentation observations, not an executed comparative benchmark. The Integrate
page routes readers by their actual input—raw text, partial stream, decoded
object or validated application object—and links the existing host profiles.
The later 13 October local-engine record stays separate from the 9 October
observation and from the synthetic five-adapter trial.

Run `python3 tests/verify_triage.py` with the identified core, typed, providers
and jsonschema checkouts beside this repository and Cargo dependencies already
cached. The verifier creates isolated local clones of those four revisions,
fetches cached dependencies offline and checks that providers/schema code is
not in the trial's normal dependency graph. Their manifests are needed for
source-path resolution, not model transport. It compiles the exact documented
manifest/program, homepage excerpt and contrasting inputs offline. Its temporary
consumers and execution record stay under `/tmp`; none is a website build input,
anonymous GitHub-access check or registry-install claim.

The existing MCP forecast recipe stays in the detailed integration article;
its accepted/schema-refusal fixtures and the per-language tool-argument
quickstarts remain unchanged. Native language checks differ. The parser report
does not run JSON Schema validation; the host owns additional checks and dispatch.

The ecosystem page starts with all eight implementation/distribution repositories
and the job each owns, not a featured vendor. Parsing, schema projection,
provider conversion, optional transport, bindings, CLI and portable tests remain
independently useful. Its schema-only example demonstrates a required-set change
with the original schema retained; `tests/verify_schema.py` runs the exact program
and manifest against an isolated identified source checkout, then separately
checks the contrasting instance decisions with an independent validator. Run it
with cached Cargo dependencies, like the triage verifier above.
The provider table separates actual wire surfaces from client profiles; local
Ollama, llama.cpp and vLLM paths sit beside hosted adapters. Synthetic transport
tests are not live deployment verification. The current mirror carries the
same 30-case provider index as its pinned authoring source. The MCP boundary
suite has a separate index.

The provider-contract page demonstrates a narrower, executable portability
claim: five Rust Chat codecs, one original schema, one type and one application
acceptance function. `python3 tests/verify_portability.py` clones the same four
pinned sources as the triage verifier, executes the exact page program and
manifest, then adds rejection, schema/rule, completion, reasoning and unsupported
feature controls. It uses cached dependencies, no client/HTTP/async runtime and
synthetic non-streaming replies; it establishes neither live compatibility nor
equivalent model behavior. Run with `RUSTUP_TOOLCHAIN=1.88.0` as well to check
the documented minimum Rust version. Neither verifier nor sibling sources are
website build inputs. The existing hero, language entry points, whole-family
map and OpenRADIS-derived design are retained.

The 27 September ecosystem review used primary infrastructure-launch discussions
as editorial context, not product evidence. Short executable examples, visible
limitations and a clear next step are presentation choices; no causal psychology,
popularity forecast, comparative benchmark or adoption claim follows. No private
strategy file, external reference site or research artifact is a build input.

The homepage and `source/examples.md` contain fixture insertion markers.
`build.py` replaces them with escaped inputs and independently specified
expected envelopes from the pinned core's `contract/` Git objects. This is
reference data, not a browser parser or an implementation execution result.
The fixture schema supplies the report version; core's Cargo manifest supplies
the package version. Neither establishes registry availability.

RFC wording and Markdown heading IDs are retained. The renderer adds a reading
guide organized by developer questions, source status, contents links, linked
section titles and editorial labels around normative clauses. The homepage has
no visible permalink markers; its section IDs still work. Headings that already
contain a link are left intact rather than nesting links. Chronology notices compare acceptance records with
the explicit 20 September 2026 editorial review date, not the build clock. The
index derives its findings from the pinned RFCs; corrected records disappear
from the notice on rebuild. Resolving the underlying records requires a
core-owned maintainer decision. No date is silently rewritten.

RFC 0006 remains a community-review draft, not an accepted ABI or launch gate.
The ecosystem and implementation routes invite concrete language/deployment
needs without requiring a patch or suggesting that Zig/C++ bindings already
ship. Existing Rust, Python and Node surfaces remain distinct from that proposal.

Long guides have a sticky section index that can scroll on short desktop
viewports and flows above the text on narrow screens; native disclosures, code
and table regions support keyboard use.
The system-font design, light/dark palettes and print rules
need no scripts. Page-specific share descriptions describe the corresponding
reader task. Browser screenshots and execution records are verification
artifacts, never website build inputs.

The visual design matches the owner's OpenRADIS reference site. `source/style.css`
contains its reviewed 26 September 2026 shared stylesheet snapshot (MIT OR
Apache-2.0), SHA-256
`0d9aaea5a3b51fbbac5d0d2df6e1fde9b21236aa37edc9c132b6f039768976af`,
followed by LLMSerde-only evidence components. The shared palette, system fonts,
page width, masthead/navigation, hero, reader routes, document sidebar, tables,
code blocks and print rules stay together. The longer LLMSerde headline uses
the available hero column rather than the reference's nine-character measure.
The snapshot regression test requires an explicit update when that shared
design is intentionally revised. OpenRADIS is read-only reference material,
not a checkout, network resource or private repository required by this build.

The homepage's first Markdown heading supplies the visible headline and anchor.
`<!-- HERO_TITLE -->` places it inside the two-column hero. The renderer refuses
a missing or repeated slot. Site-page eyebrows precede the title visually,
while documentation and RFC text, links and original heading IDs are retained.

For a draft preview, serve `_build/` instead of the root. A dirty preview is
explicitly marked and cannot be exported. After reviewing and testing source,
commit it, run the build with a verified full core SHA, run `export.py`, test,
and commit the generated output separately. Screenshots and browser tooling
belong outside this repository's exported tree.

## GitHub Pages hosting

The organization site lives in
[`llmserde/llmserde.github.io`](https://github.com/llmserde/llmserde.github.io).
The custom domain is `llmserde.org`.

1. In Settings → Pages, select **Deploy from a branch**, `main`, `/(root)`.
   GitHub Pages serves the committed HTML. The `.nojekyll` file disables Jekyll.
2. Verify domain ownership in the organization's Pages settings with GitHub's
   supplied TXT value, then set the repository custom domain to `llmserde.org`.
3. Check that the apex records match GitHub's documentation and the `www`
   CNAME points to `llmserde.github.io.`. Preserve the existing mail records.
4. Enable **Enforce HTTPS** once GitHub's certificate is ready. Check the apex,
   www redirect, RFC links, mobile layout and source links while signed out.

Public source access and package publication are separate. Update the install
instructions only after testing fresh installs from the target registries.

The build writes `CNAME` locally. For hosting and DNS settings, see GitHub's
[Pages guide](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
and [custom domain instructions](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Contact

The maintainer confirms that `hello@llmserde.org` and `security@llmserde.org`
are working. The [contact page](source/contact.md) explains which address to
use. The manifest records `maintainer_confirmed`. The build sends no email
and performs no independent delivery test.

Code and documentation retain their MIT OR Apache-2.0 project licences. Referenced
third-party materials retain their own rights. No upstream corpus payloads or
native binaries are copied into this site.
