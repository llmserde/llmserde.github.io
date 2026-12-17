# Your code.

<p class="eyebrow">03 / Implementers</p>

<p class="lede">Replay the cases against your implementation, or produce the acceptance envelope from your own parser. Nothing here requires installing LLMSerde.</p>

This route is for people who maintain a model SDK, a validator, an agent
runtime, an MCP host, or a parser in another language. You do not have to migrate
to the libraries to benefit from the contracts. Keep your architecture; compare
one decision with a named expectation. The useful first contribution is a
disagreement with good evidence.

## Three things to replay

| Suite | What it decides | Needs | Expected result |
|---|---|---|---|
| [Acceptance envelopes](reproduce.html#replay-the-acceptance-contract-envelopes) | Does your parser produce the same envelope for eighteen reference inputs? | Your parser and JSON | Structural equality: member order immaterial, strings exact, booleans distinct from numbers |
| [Provider corpus](reproduce.html#replay-the-provider-corpus) | Does your decoder observe what each vendor's documented wire format says? | Python 3.10, standard library | 27 pass, 3 unsupported of 30 with the reference decoder; your adapter reports its own scope |
| [Boundary suite](reproduce.html#replay-the-boundary-suite) | Does your host record admission, dispatch, interaction, result and outcome as separate decisions? | Python 3.10; `jsonschema` for the schema stage | 9 pass with a validator; 3 pass, 6 unsupported without one |

Each runner refuses to report a complete scope it did not execute, and each
carries negative controls. A report names its reporter and the identities of
the runner, schema and corpus it ran against.

The reviewed provider mirror distributes the same index as its identified
authoring source. Record the index hash when you replay it so another reader can
compare the same cases. The project maintains both the mirror and the reference
implementation. [Mirror revision and reproduction instructions](reproduce.html#replay-the-provider-corpus)

## Implement the envelope

The acceptance report is a JSON document with a schema and golden cases. An
implementation is conformant when it turns the eighteen reference inputs into
envelopes structurally equivalent to the expected ones. Whitespace and member
order are never semantics. The clauses that matter most when you write your
own: select once, then decode; check duplicate keys and unsafe integers before
building any value; record `not_run` for what you did not do; report
preservation as `unknown` unless you can prove otherwise.

[The contract, clause by clause →](rfcs/0004-acceptance-report.html)
· [Envelope schema and reference cases →](examples.html)

You keep your policy. An implementation may refuse all normalization, or admit
prose under a documented profile; the envelope records what happened either way,
so two implementations can disagree about what to permit while agreeing about
what occurred.

## Bring your SDK to the corpus

The corpus ships with a bridge that drives the installed OpenAI Python SDK's own
parser and stream accumulator against the Chat cases, with corruption controls
that prove the SDK was on the measured path. It is the template for an adapter:
a small file exporting decoders per protocol, a pinned dependency lock, and an
execution manifest.
[Run the SDK bridge →](reproduce.html#run-the-sdk-bridge)
· [Find a provider surface to work on →](compatibility.html#wire-codecs)

## Host a tool call

The Rust host recipe is the reference for an MCP boundary: one type is the tool
contract at both ends, the original schema is retained beside its projection,
completion is checked before parsing, and the typed value is revalidated before
dispatch. In December 2026 the recipe passed 33 offline tests with
`rmcp 3.13.0`, including JSON-RPC through the official SDK.
[Run the recipe →](reproduce.html#run-the-mcp-host-recipe) · [RFC 0005](rfcs/0005-mcp-acceptance-boundary.html)

## Bind another language

Rust, Python and Node are the implemented surfaces. [RFC 0006](rfcs/0006-typed-admission-across-languages.html)
proposes one C ABI over the core, text and configuration in and the versioned
envelope out, with typed decoding left to the caller's runtime. It would reuse
the envelope fixtures alongside new ABI ownership and platform tests.

The proposal is not shipped or required for the first release. C++, Zig and
other language choices are open for community review; no second parser is
needed to bind the existing Rust core. Start with the application you want to
build, its deployment constraints and the checks its own types require.
[Help shape the proposal →](rfcs/0006-typed-admission-across-languages.html#decision-status-and-feedback)
A use case or a measured bottleneck is useful feedback even without a patch.

## File a disagreement

A useful case contains the component and version, a small input, the observed
envelope or rejection, the expected behaviour and the reason for that
expectation. Remove credentials and personal data. For provider cases, state the
protocol and the implementation serving it, and whether the payload is a copied
example, a synthetic case derived from a contract, or a redacted capture.
Expectations are never regenerated to match an implementation's failure.

[Contribution process →](project.html) · [Contact and security routes →](contact.html)
