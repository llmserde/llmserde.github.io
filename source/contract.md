# Read the boundary.

<p class="eyebrow">The contract / Reading map</p>

<p class="lede">Existing standards. Definitions LLMSerde adds. Proposals still open. Keep all three distinct.</p>

<div class="status-block">
<p>See the <a href="#exact-artifact-set">exact artifact set</a> for the package, report and corpus versions. The normative documents are the <a href="rfcs/index.html">project RFCs</a> and the contract files they cite; a contradiction here is a website defect, not a change to the contract. Project RFCs are decisions of this project, not IETF standards or certification.</p>
</div>

## Start here

Read one input and its report on the [examples notebook](examples.html). Then
read [RFC 0004](rfcs/0004-acceptance-report.html), the acceptance contract, in
this order: the [promise](rfcs/0004-acceptance-report.html#promise), [select
once, then decode](rfcs/0004-acceptance-report.html#select-once-then-decode),
[check before conversion](rfcs/0004-acceptance-report.html#check-before-conversion),
[inspect the evidence](rfcs/0004-acceptance-report.html#inspect-the-evidence).
Then choose the evidence for your role on [Implement](implement.html).

### Take the parser contract with you

The [standalone bundle instructions](https://github.com/llmserde/llmserde/blob/main/contract/README.md#use-the-standalone-bundle)
build a ZIP from an identified source checkout. It includes RFC 0004, the
JSON Schema, fixture inputs, complete expected envelopes, licenses and
checksums. With Python alone you can inspect a reference rejection or compare
one record produced by your own implementation.

**What does a match prove?** The supplied record agrees with the reference for
that input and policy. Copying the expected envelope also passes. To establish
who ran the checks and what they observed, retain separate execution evidence.
The same truncated input has two expectations because callers can choose strict
rejection or explicit repair. [Compare the two policies →](examples.html#truncation)

<p class="category">A / Existing standards and tools LLMSerde relies on</p>

## The vocabulary LLMSerde uses

| Concern | Defined by | How LLMSerde uses it |
|---|---|---|
| JSON text, including the whitespace a value may carry | RFC 8259 | The parser's effective syntax; strict whole-input JSON is a policy a host applies from the report, not a new grammar |
| JSON Schema validation | JSON Schema, including Draft 2020-12 | Report-returning parsing leaves `checks.schema: not_run`; choose your validator and dialect. Python/Node also have a separate `validate()` convenience API without a report |
| Typed deserialization in Rust | Serde | `from_llm_with_report::<T>` hands the selected, checked value to your `Deserialize` type |
| Provider structured output and strict tool schemas | Each provider's own API contract | Codecs convert requests and replies. The separate schema normalizer reports its projection changes; codecs do not automatically run it |
| Tool and context exchange | Model Context Protocol, revision 2026-07-28, through the official Rust SDK | Used by one host recipe; the parser has no MCP dependency |
| Event streams | WHATWG server-sent events; newline-delimited JSON | Framing and assembly with explicit size limits; provider semantics are layered above |

These standards and tools remain distinct from the application's acceptance
policy. Parsing can extract and normalize text, and can reject otherwise valid
JSON for duplicate keys, numeric limits or resource limits. Schema conformance
is a separate check. The [integration reference](../docs/INTEGRATION-REFERENCE.md#python-and-node-entry-points)
distinguishes the report APIs from the bindings' value-only schema helpers.

<p class="category">B / Definitions LLMSerde adds</p>

## The acceptance envelope

A value comes back with a report, and the report is a versioned JSON contract
with golden cases, so it can cross a process, a language or an implementation
boundary unchanged.

| Clause | What it fixes | Where |
|---|---|---|
| Select once, then decode | More than one discovered candidate is refused before any is tried; explicit `first` or `last` selects by source order; a type rejection never triggers a search for another value | [RFC 0004 §select once](rfcs/0004-acceptance-report.html#select-once-then-decode) |
| Check before conversion | Duplicate decoded names, including escaped equivalents, and integers outside the safe range are rejected before a map or your type is built | [RFC 0004 §check before conversion](rfcs/0004-acceptance-report.html#check-before-conversion) |
| Inspect the evidence | Byte spans for the selection, stable operation codes for extraction, normalization, salvage and repair, and per-check results that distinguish `passed`, `failed` and `not_run` | [RFC 0004 §inspect the evidence](rfcs/0004-acceptance-report.html#inspect-the-evidence) |
| Recovery is opt-in and reported | Truncation repair and nested salvage are off by default; a recovered value carries the `recovered` disposition through serialization | [RFC 0001](rfcs/0001-approximations-are-opt-in.html) · [RFC 0004 §recovery](rfcs/0004-acceptance-report.html#recovery-and-consumer-boundaries) |
| Preservation is unknown unless proven | A custom decoder can drop or coerce; the report says `unknown` rather than implying no loss | [RFC 0004 §inspect the evidence](rfcs/0004-acceptance-report.html#inspect-the-evidence) |

The same envelope is produced by the Rust core, the Python and Node bindings and
the CLI, and checked against eighteen reference cases.

## Fixtures come from vendors, not from the implementation

Every provider case records its provenance and an expectation stated
independently of what the code returns. Cases include synthetic payloads derived
from named vendor contracts, not only copied vendor examples or live captures.
Assertions are structural or executable,
never substring matches, and every harness carries a case that proves it can
fail. The replay report vocabulary is `pass`, `fail`, `unsupported` and
`not_run`, with preservation reported on a separate axis.
[RFC 0002](rfcs/0002-fixtures-come-from-vendors.html) · [Replay the corpus →](reproduce.html#replay-the-provider-corpus)

## The projection report

A provider-facing schema is a projection of yours. LLMSerde's normalizer can
seal objects, rewrite required sets and remove keywords a strict subset does not
support, and it reports observed changes at JSON pointers without generating a
grammar. Reference expansion is summarized; changes inside the expanded subtree
are not exhaustively itemized. Keep the original schema for instance validation.
The report describes this normalizer, not a provider's internal
enforcement, and it is not validation. Keep the original schema for that.
[Schema guarantees →](guarantees.html)

## Host decisions, kept apart

Two definitions live in the recipe and the boundary suite rather than in the
parser contract, and are labelled as such. A host's **argument profile** applies
strictness from the report's own evidence: `NativeStrict` admits a value only
with JSON whitespace around it and no normalization; `TextAdmission` lifts that
for model prose. The **boundary suite** records five separate decisions for a
tool call: admission, dispatch, interaction, result availability and outcome, so
that a request awaiting input is never mistaken for a refused one, and an error
result is available yet unsuccessful.
[Walk through the recipe →](valid-json-is-not-an-accepted-action.html) · [RFC 0005](rfcs/0005-mcp-acceptance-boundary.html)

## In process, by construction

The parser crates carry no HTTP client and no async runtime. Transport lives in
exactly one crate, and a layering test fails if that ever changes. Nothing
routes traffic through a gateway the application does not own.
[Architecture →](architecture.html)

<p class="category">C / Proposals, not shipped</p>

## What remains provisional

| Proposal | Status | What exists today |
|---|---|---|
| A wider MCP integration beyond one recipe | [RFC 0005](rfcs/0005-mcp-acceptance-boundary.html), draft | One offline Rust host recipe with `rmcp 3.13.0`; no `llmserde-mcp` package, no MCP conformance claim |
| Typed admission in C++, Java, Go and C# through a C ABI | [RFC 0006](rfcs/0006-typed-admission-across-languages.html), draft | Rust, Python and Node only; the envelope's structural-equivalence rule is defined, no header or library is built |
| The acceptance envelope as a contract a second, independent parser implements | Direction stated in [Project](project.html) | The contract files and reference cases; no independent implementation exists |

## Evidence boundary

Passing the reference cases establishes that an implementation produces the
expected envelope for those inputs. Replaying the corpus establishes that a
decoder observes what the vendor's documented wire format says. Passing the
boundary suite establishes that a host records the five decisions the suite
expects. None of it establishes live provider behaviour, preservation through an
opaque decoder, external adoption or conformance to any external standard.
[What passing does and does not establish →](reproduce.html#what-passing-does-and-does-not-establish)

## Exact artifact set

<!-- CORE_IDENTITY -->

| Artifact | Count | Where |
|---|---|---|
| Acceptance contract reference cases | 18 inputs with expected envelopes | `contract/` in the core repository |
| Provider corpus, format v1 | 30 authoring cases, 5 wire protocols, 7 implementations. Reference replay returned 27 pass and 3 unsupported. | [Reproduce from the identified mirror or its authoring source](reproduce.html#replay-the-provider-corpus) |
| MCP-boundary suite | 9 cases, a sibling suite never added to the corpus count | `llmserde-providers/conformance/boundary` |
| MCP host recipe | 33 offline host tests on the 26 November candidate | [Recipe revision and commands](reproduce.html#run-the-mcp-host-recipe) |
| External SDK bridge | 7 Chat cases, including 2 synthetic vLLM cases. The other 23 corpus cases were outside this replay. | [Project-maintained SDK bridge and its mock transport](https://github.com/llmserde/llmserde-conformance/tree/973514886744298d9b6a9f57c8152db7556fb53b/examples/openai_sdk) |

Counts describe the current artifacts, not certification strength.
[Reproduce every one of them →](reproduce.html)
