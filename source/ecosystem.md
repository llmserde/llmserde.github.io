# Parts you can build on.

<p class="eyebrow">02 / Hosts and integrators</p>

<p class="lede">Use the parser without the client. Use the codecs without the parser. Test your implementation without using either.</p>

An LLM integration has several different jobs: interpreting a provider's stream,
turning generated text into application objects, and checking the contract those
objects must meet. Putting them in one wrapper makes it harder to tell which
layer made a decision. LLMSerde gives those jobs separate APIs and test cases.

The organization is a family of libraries, bindings and portable contracts—not
one mandatory stack. The [MCP host recipe](valid-json-is-not-an-accepted-action.html)
is one composition of those parts, not the definition of the project.

Changing providers? [Keep the application contract; change the wire adapter →](provider-contract.html)
The offline trial uses five adapters and the same original schema, type and
application checks. It shows reusable plumbing, not interchangeable model behavior.

## Repository responsibilities

Rust libraries 0.1.0 are on crates.io. [Try the triage example with Cargo](use.html#run-the-triage-example)
or choose a library directly.

- [`llmserde`](https://crates.io/crates/llmserde/0.1.0) for parsing and reports
- [`llmserde-typed`](https://crates.io/crates/llmserde-typed/0.1.0) for typed Rust values
- [`llmserde-jsonschema`](https://crates.io/crates/llmserde-jsonschema/0.1.0) for schema tools
- [`llmserde-providers`](https://crates.io/crates/llmserde-providers/0.1.0) for provider protocols
- [`llmserde-client`](https://crates.io/crates/llmserde-client/0.1.0) for HTTP transport
- [`llmserde-cli`](https://crates.io/crates/llmserde-cli/0.1.0) for command-line checks, also available via [signed APT for amd64](https://llmserde.org/apt/)

[Install LLMSerde 0.1.0 for Python from PyPI](install.html#python) or
[build the Node.js addon from source](getting-started.html#typescript-infer-from-runtime-validation). The table links to public source revisions, including the CLI.
[Check release status](launch.html).

| You need to… | Component | Its boundary |
|---|---|---|
| Extract and parse supplied text; inspect the decision | [llmserde](https://github.com/llmserde/llmserde/tree/46c2d8de99c0f3764519215c37d1ddd41b83ac1a) | Parsing policy, reports, bounded opt-in recovery and protocol-neutral stream framing; no HTTP |
| Get your own Rust object with that report | [llmserde-typed](https://github.com/llmserde/llmserde-typed/tree/3ba99f641fcb48fde2f007c0ddb0986c78515009) | Thin Serde entry points over core; no second parser or schema validator |
| Use the parser from Python or Node | [llmserde-bindings](https://github.com/llmserde/llmserde-bindings/tree/d912933481468960027abcc643d95ce0bf9c40be) | Native parsing/schema subset and runtime-decoder callbacks; no model-client binding |
| Generate a schema, inspect a projection or compile a scoped grammar | [llmserde-jsonschema](https://github.com/llmserde/llmserde-jsonschema/tree/5414f2de7d52ad9ee764d1b76f7cbecde501a4c4) | Independent schema utilities; projection is not instance validation |
| Interpret provider requests, responses and stream events | [llmserde-providers](https://github.com/llmserde/llmserde-providers/tree/9a772fe13f0c9cf45cf25f31441b646fd666964d) | Wire types, conversion, delta decoding and explicit accumulation; no transport or application policy |
| Send a model request | [llmserde-client](https://github.com/llmserde/llmserde-client/tree/8b936128f0b167a1deadf50c0ed981c5ad008c18) | Optional HTTP/authentication and bounded SSE/NDJSON transport; no retry loop or agent runtime |
| Inspect files, run batch checks or call a model from the shell | [llmserde-cli](https://github.com/llmserde/llmserde-cli/tree/69ae5401cf4ef93316a08ea0f2a74b93a134a8ee) | Composes the libraries; offline commands do not require model transport |
| Test a different SDK or implementation | [llmserde-conformance](https://github.com/llmserde/llmserde-conformance/tree/973514886744298d9b6a9f57c8152db7556fb53b) | Generated plain-JSON provider/boundary suites; cases are authored in providers, not the mirror |

These are not eight installation prerequisites. Schema utilities and provider
conversion can each be used without the parser. The parser and bindings need
no client. The CLI can be built without transport features. The conformance
cases can be used without any LLMSerde runtime.
[Architecture and dependency boundaries →](architecture.html)

## Choose an entry point

| You work in | Start here | What reaches your code |
|---|---|---|
| Rust | [Deserialize into your type](getting-started.html#rust-deserialize-and-inspect) | Your `T: DeserializeOwned`, with the parsing report beside it |
| Python | [Compose a runtime decoder](getting-started.html#python-compose-a-runtime-decoder) | The value your synchronous decoder validates and returns |
| TypeScript / JavaScript | [Infer from runtime validation](getting-started.html#typescript-infer-from-runtime-validation) | A decoder-checked value; a TypeScript assertion alone performs no runtime check |
| Shell scripts | [Inspect a CLI result](getting-started.html#inspect-a-cli-result) | A JSON acceptance or rejection envelope |

Python and Node bind the same Rust parser and compose application decoding in
their own runtime. They expose the documented parsing/schema subset, not
provider clients. Native type semantics differ: for example, JavaScript cannot
distinguish JSON `2` and `2.0` after conversion to Number. The existing
[Pydantic and Zod recipes](https://github.com/llmserde/llmserde-bindings/tree/d912933481468960027abcc643d95ce0bf9c40be/recipes)
exercise the choices around required fields, coercion and recovery. Validators
are installed separately; neither is required by LLMSerde.

[Getting started](getting-started.html) distinguishes source preparation and
verified local build artifacts from published packages. After dependency acquisition,
parsing supplied text works offline. Model invocation requires the endpoint and
credentials chosen by the caller.

## Keep the application contract yours

The model proposes data. You supply the target type or runtime decoder, choose
candidate and recovery policies, and decide whether the value is usable in your
application. When you have a JSON Schema, retain the original and validate with
your chosen validator and dialect. A provider-facing projection serves a
different purpose; it does not replace that contract.

The parsing report records parsing and conversion checks. JSON Schema validation
and application rules are separate operations, with their own results. This is
what lets you inspect a transformation or retry a check on captured text without
asking a model to generate a different answer.

[See one contract checked across five adapters →](provider-contract.html)
The supported Rust Chat clients also share `ProviderClient::chat` and
`chat_stream`; native OpenAI Responses has its own API. Changing an endpoint,
credentials and model ID does not establish equivalent capabilities or behavior.
Bindings expose parsing and runtime decoding, not these provider-client APIs.

[Follow a value through those checks →](valid-json-is-not-an-accepted-action.html)
· [Understand schema guarantees →](guarantees.html)

### Choose by what you hold

<dl class="ownership-list">
<div><dt>Raw text: reply or tool arguments</dt><dd>Apply your parsing policy before information is lost in decoding. Keep the raw text and report beside the original schema and separate application checks.</dd></div>
<div><dt>A partial stream</dt><dd>Accumulate explicitly (<code>StreamAccumulator</code> or your SDK), check the completion state you require, then parse the completed text. Keep completion evidence; an accumulated response is not an archive of every event.</dd></div>
<div><dt>A decoded object</dt><dd>Validate that object directly. Re-serializing cannot recover duplicate keys, number spelling or dropped fields.</dd></div>
<div><dt>An already validated object</dt><dd>Usually no additional parsing is needed. Add a component only for an identified remaining need; permission and dispatch decisions stay with your application.</dd></div>
</dl>

Two selections stay separate. **Provider eligibility**—whether this output
should be parsed at all: a completed tool call rather than a refusal, the content
block you chose, the terminal state you require—belongs to your SDK or provider
codec and your host. **Lexical selection**—which JSON candidate inside the
supplied text becomes the value—belongs to the parsing policy. The parser sees
only the text you pass; it cannot make that text eligible. Whether extraction or
normalization is acceptable for native argument text is a further host policy.
If original-schema validation must precede a decoder's defaults or coercions,
parse to a generic JSON value first, validate it, then decode and revalidate the
value intended for dispatch, as the host recipe does.
[Compare the `NativeStrict` and `TextAdmission` profiles →](valid-json-is-not-an-accepted-action.html#the-same-evidence-can-support-different-policies)

### A projection can change what is required

Suppose an incident summary requires `summary`, while `assignee` is optional.
The schema normalizer makes every declared property required and seals objects.
That is a different contract—not just tidier JSON. This source-only example
shows the original staying unchanged beside the projected schema and its report:

```rust
use llmserde_jsonschema::normalize_for_constrained_output_with_report;
use serde_json::json;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let original = json!({
        "type": "object",
        "properties": {
            "summary": {"type": "string"},
            "assignee": {"type": "string"}
        },
        "required": ["summary"]
    });
    let projected = normalize_for_constrained_output_with_report(
        original.clone(), Default::default(),
    )?;
    assert_eq!(original["required"], json!(["summary"]));
    assert_eq!(projected.schema["required"], json!(["assignee", "summary"]));
    assert_eq!(projected.schema["additionalProperties"], false);
    assert!(!projected.issues.is_empty());
    println!("{:#?}", projected.issues);
    Ok(())
}
```

<details><summary>Run this schema-only example</summary>

Requires Rust 1.88+, Git and source access. In a new working directory:

```bash
git clone https://github.com/llmserde/llmserde-jsonschema.git
git -C llmserde-jsonschema checkout --detach 5414f2de7d52ad9ee764d1b76f7cbecde501a4c4
mkdir -p schema-demo/src
cd schema-demo
```

Save the program above as `src/main.rs`, and this as `Cargo.toml`:

```toml
[package]
name = "schema-demo"
version = "0.0.0"
edition = "2021"
rust-version = "1.88"
resolver = "3"

[dependencies]
llmserde-jsonschema = { path = "../llmserde-jsonschema" }
serde_json = "1"
```

Acquire dependencies once, then run locally. Resolver 3 prefers dependencies
compatible with Rust 1.88 but does not guarantee compatibility. Keep the
generated `Cargo.lock` to repeat the selected third-party graph:

```bash
cargo generate-lockfile
cargo fetch --locked
cargo run --locked --offline
```

Initial acquisition may use the network; with a populated cache,
`cargo generate-lockfile --offline` works too. No other LLMSerde repository,
parser, provider or HTTP client is needed. This is a local-source check, not a
public registry install or a provider-enforcement test.

</details>

Your validator checks the original when optional assignment is the application
rule. This code performs no instance validation. The projection report describes
this normalizer's changes, not what a model server will enforce.
[Exact and approximate grammar limits →](guarantees.html)

## Provider conversion is not model transport

A Chat tool call can carry argument text; another protocol carries an input
object; a stream can carry fragments or whole calls. Repeated text might be
another delta, not a duplicate to discard. Those are wire-format questions,
not application policy.

`llmserde-providers` owns canonical `ChatRequest`, `ChatResponse` and
`ChatStreamChunk` types, conversion traits and provider-specific stream
semantics. Delta decoding does not accumulate the answer; use
`StreamAccumulator` explicitly when you want the completed response.
OpenAI Responses keeps its own native items and lifecycle rather than being
flattened into Chat. Native extras are retained on documented paths; an
accumulated response is not a complete archive of original events or bytes.

Bring your own HTTP client, or use `llmserde-client`. It owns endpoints,
credentials, size limits and transport. It classifies retryable failures but
does not retry for you. Neither library executes tools or manages conversations.
[Conversion and stream APIs →](https://github.com/llmserde/llmserde-providers/blob/9a772fe13f0c9cf45cf25f31441b646fd666964d/README.md)
· [Client API and transport limits →](https://github.com/llmserde/llmserde-client/blob/8b936128f0b167a1deadf50c0ed981c5ad008c18/README.md)

## Provider surfaces

The implemented adapters are listed together below. An adapter's presence is
not a claim of full API coverage or of live compatibility with every deployment.
[Inspect provider evidence and open contributions →](compatibility.html)

| Wire surface | Provider representation | Optional Rust client | Feature |
|---|---|---|---|
| OpenAI Chat Completions | Canonical Chat through `OpenAi` | `OpenAiClient` | `openai` |
| OpenAI Responses | Native Responses types and lifecycle | `ResponsesClient` | `openai-responses` |
| Anthropic Messages | `Anthropic` | `AnthropicClient` | `anthropic` |
| Google Gemini `generateContent` | `Google` | `GoogleClient` | `google` |
| Mistral Chat | `Mistral` | `MistralClient` | `mistral` |
| Ollama compatible Chat | `OllamaOpenAi` | `OllamaClient` | `ollama` |
| Ollama native `/api/chat` | `OllamaChat` | `OllamaNativeClient` | `ollama` |
| llama.cpp compatible Chat | `LlamaCpp` | `LlamaCppClient` | `openai` |
| vLLM Chat | `Vllm` | `VllmClient` | `openai` |

Hugging Face Inference Providers, Qwen and Kimi have named client/CLI
profiles. oMLX has a named Rust client configuration, not a dedicated CLI
selector. These reuse OpenAI Chat conversion, not new wire protocols.
[oMLX constraint downgrades and profile limits →](https://github.com/llmserde/llmserde-client/blob/8b936128f0b167a1deadf50c0ed981c5ad008c18/docs/OMLX.md)
Other compatible endpoints can be configured, but a base URL
does not establish support for a model, modality or strict schema setting.
[Profile guides and per-surface evidence →](support.html)

Native decoding, canonical conversion, stream accumulation and continuation
have separate retention rules. An accumulated response is not a complete
archive of provider events, original bytes or opaque continuation state.

For Gemini tool turns, keep the complete assistant message and read through
the final streaming Part. Even an empty text Part can carry the signature
needed for the next request. Native Ollama uses the returned tool ID when
available. Qwen4-Max summarized turns can carry a separate encrypted value.
[See the model-specific checks and contribute a result →](compatibility.html#what-still-needs-a-deployment-check)

### Local and self-hosted models

Use the same parsing entry points with text from your existing SDK, whether
the server is local or remote. Completion/refusal state stays with that SDK;
keep reasoning separate from the object your application accepts.

In a local AirLLM 4.0.1 run on a Radeon, Qwen3-4B read a fictional note
promising an order number later. It filled the field with `ORDERNUMBERTOFOLLOW`.
A Python decoder accepted the string. A lookup in a one-entry example order
register sent the saved draft for review, without another generation.
[Replay the AirLLM receiving note →](../docs/REPRODUCE.md#replay-an-airllm-receiving-note)

For optional LLMSerde transport, choose the server's actual surface: Ollama's
native NDJSON and compatible SSE paths are different; llama.cpp and vLLM have
named Chat adapters. The CLI selects these clients rather than duplicating
their conversion logic. Server configuration, model/template capabilities and
original-schema validation remain explicit integration work.
[Local-server and named-profile scope →](support.html#available-adapters-with-limited-evidence)

The 9 October local journey used Qwen 3 8B through Ollama 0.33.3's
native and compatible Chat routes, and through its bundled llama-server.
Nonstreaming and streaming output became the same application object; separate
schema/type controls and truncation refusal passed. This is evidence for those
identified deployments, not every model or an upstream llama.cpp release.
[Exact local execution and limits →](../docs/ACCEPTANCE-VERIFICATION.md#local-qwen-deployment-check-9-october-2026)

A later local record, dated 13 October 2026, covers Ollama native and compatible
Chat, vLLM 0.31.0+rocm723 with Qwen3-4B, and upstream llama.cpp with the existing
Qwen3:8b GGUF. Structured output, reasoning separation, tool proposals and
refusal controls passed for those configurations. See the client's
[transport verification notes](https://github.com/llmserde/llmserde-client/blob/8b936128f0b167a1deadf50c0ed981c5ad008c18/docs/TRANSPORT-VERIFICATION.md),
which identify its deployments, revisions and limits. It is a functional check
of those deployments, not a benchmark, and it does not replace the record above.

### Using a local model with vLLM

`VllmClient` uses the dedicated `Vllm` adapter for `/v1/chat/completions`.
Native `reasoning` maps to canonical `reasoning_content`, including streamed
deltas and the reverse mapping for outgoing history. Conflicting aliases are
rejected. The split remains: **providers converts the protocol; client owns
HTTP/SSE; your application owns acceptance.**

[Run the Rust example →](https://github.com/llmserde/llmserde-client/blob/8b936128f0b167a1deadf50c0ed981c5ad008c18/docs/VLLM.md)
· [CLI configuration →](https://github.com/llmserde/llmserde-cli/blob/69ae5401cf4ef93316a08ea0f2a74b93a134a8ee/README.md#vllm-chat)

The adapter has synthetic corpus, conversion and loopback transport tests.
Those checks do not establish live compatibility for an untested vLLM version,
model or chat template. This path covers Chat Completions, not every vLLM API.

## More languages, the same boundary

The ambition is for an engineer working in C++, Zig, Java, Go, C# or another
language to obtain a value in that language's own types, in process, while
retaining the same inspectable parsing evidence. [RFC 0006 proposes a C ABI](../docs/rfcs/0006-typed-admission-across-languages.md)
over the shared core: text and configuration in, the versioned envelope out,
then typed decoding in the caller's runtime.

**The C ABI is proposed, not shipped.** There is no header, shared-library
distribution or arbitrary-language binding to install today. Rust, Python and
Node are the implemented language surfaces. Independently of that proposal,
the [JSON report contract](rfcs/0004-acceptance-report.html) and
[reference envelopes](examples.html) give other implementations a concrete
behavior to inspect and compare. A common envelope does not make native type
semantics identical.

The next language is an open community question, not a requirement for the
first release. The recommendation is to reuse the Rust core, not build a second
parser. A thin Zig or C++ binding would extend access; it would not by itself
make parsing faster. Bring a concrete application, target platform and linking
constraints to the [RFC discussion](../docs/rfcs/0006-typed-admission-across-languages.md#decision-status-and-feedback).
You can help choose the direction without committing to implement it. A C ABI,
Wasm, packaging and maintenance ownership remain proposals to review.

## MCP applications

An MCP host is a useful place to see the pieces work together: a model proposes
arguments, and the host turns them into the value a tool will receive. The
existing Rust recipe retains the discovered original schema, parses the text,
validates the parsed value, converts it into `ForecastArgs`, and revalidates
the serialized value intended for dispatch. The host records each stage
separately. This is one offline Rust recipe using `rmcp 3.13.0` and protocol
revision `2026-07-28`. [Walk through the recipe →](valid-json-is-not-an-accepted-action.html)

MCP carries tool and context contracts between applications. LLMSerde's parsing
and evidence fit beside an MCP SDK; ordinary parsing has no MCP dependency.

| Application | Proposed llmserde contribution | Responsibility retained elsewhere |
|---|---|---|
| MCP host using one or more model providers | Inspect completed model-proposed arguments; retain original schemas and evidence alongside provider projections | SDK discovery and wire protocol; original-schema validation; host authorization and dispatch |
| Model-backed MCP server | Parse generated output before constructing a schema-checked structured tool result | Model SDK completion/refusal state; application rules; MCP result and error semantics |
| Client consuming legacy text-only model results | Explicitly parse the selected text block and retain recovery/rejection evidence | Prefer structured results when present; do not repair MCP envelopes or flatten other content blocks |

The same [choice by what you hold](#choose-by-what-you-hold) applies to MCP.
String tool arguments, partial argument streams and model replies that must
become structured results are text. A deterministic tool that already returns a
valid typed value may need only its MCP SDK and a validator. Adding a text-repair
step to an already-decoded value would not make it more trustworthy. Parsing,
schema conformance, generation completion and permission to execute remain
separate decisions.

**Status: one Rust host recipe; the wider integration remains a draft.** RFC 0005 specifies original-schema retention, strict
execution defaults, version-pinned recipes and an independently replayable
fixture plan. A possible `llmserde-mcp` adapter is not an available package;
existing provider fixtures are not MCP interoperability evidence. Python and
TypeScript recipes would compose the existing parsing bindings with separately
installed SDKs, not imply new provider clients in those bindings.

[llmserde at the MCP model boundary — RFC 0005 →](../docs/rfcs/0005-mcp-acceptance-boundary.md)

## Initial provider scope

OpenAI Chat Completions, native OpenAI Responses and Anthropic Messages are the
priority protocol surfaces. Responses retains its native lifecycle and output
items; it is not implicitly flattened into Chat.

The reviewed authoring corpus contains 30 cases across 5 wire protocols and 7
implementations. It is one shared contribution surface: replay it
against your own implementation and file the case that disagrees, without
building Rust. Its reference Python replay reports 27 pass and 3 unsupported.
These are scoped fixture results, not a claim of complete provider coverage or
live endpoint verification. Qwen and Kimi remain configurable targets without
implementation-specific evidence in this corpus. Other adapters have
separately stated limits.

The mirror identified above includes both synthetic vLLM cases. Its source
record ties the distributed index to the providers commit that produced it.
Use the index hash when comparing two runs.
[Reproduce the provider replay](reproduce.html#replay-the-provider-corpus)

[Provider compatibility and extension plan →](support.html)

## Reproduce a check or implement the contract

The parser's [reference envelopes](examples.html) are the shortest route from a
returned value to its recorded decisions. The provider corpus and boundary
suite are plain JSON; you can replay those against your own implementation
without installing LLMSerde. The [reproduction page](reproduce.html) identifies
each suite and command. An unrelated parser can also implement the versioned
acceptance envelope and compare its decisions with the stated expectations.

A package version, acceptance-report version, provider-corpus format and upstream
API version identify different contracts. Passing selected provider assertions
does not establish whole-payload preservation. A schema or grammar translation
does not validate a model response against the original application schema.

Use the [verification record](acceptance-evidence.html) and
[release status](launch.html) for identified commits, artifacts, executed
platforms and outstanding release work. A built artifact is not automatically an installed
or executed target, and passing local verification is not public availability.
