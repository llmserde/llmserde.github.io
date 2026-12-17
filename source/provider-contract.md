# Change the provider. Keep your application contract.

<p class="eyebrow">02 / Integrators · Runnable example</p>

<p class="lede">Your issue-triage code needs a <code>Triage</code>. It should not need to know which provider wrote the reply.</p>

Provider-specific request fields, response blocks and stream events belong in
an adapter. What counts as an acceptable object belongs in your application.
LLMSerde gives those jobs separate APIs: use its Rust codecs with your transport,
add the optional client, or keep your existing SDK and use only the parser.

This example holds one original JSON Schema, Rust type, parsing policy and
application rule fixed. Five adapters encode the request and decode synthetic
replies; **the application checks do not branch on the provider**.
No request is sent and no issue is created.

## One application function, five adapters

The application code is the same after each adapter decodes its reply:

```rust
let parsed = accept_triage(&response, validator)?;
let triage: Triage = parsed.value;
let needs_review = matches!(triage.kind, IssueKind::Bug) && triage.urgent;
```

`accept_triage` is **application code defined below**, not an all-in-one
LLMSerde API. It checks the response shape and finish reason, parses into
`Triage`, validates the serialized object against the original schema with a
separate validator, and applies a rule: only a bug may be marked urgent.
The parsing report remains a parsing report; its schema and application-rule
states are still `not_run`.

This small text-only policy is not a complete provider refusal or lifecycle
guard. Those checks remain in the provider-facing integration; a canonical
finish reason alone is not evidence that every native status is consistent.

The adapters put the supplied schema in different request fields:

| Adapter used in this trial | Native request's schema location |
|---|---|
| OpenAI Chat · `OpenAi` | `response_format.json_schema.schema` |
| Anthropic Messages · `Anthropic` | `output_config.format.schema` |
| Mistral Chat · `Mistral` | `response_format.json_schema.schema` |
| Native Ollama · `OllamaChat` | `format` |
| vLLM Chat · `Vllm` | `response_format.json_schema.schema` |

The program asserts that each field contains the original schema, unchanged,
and that each decoded sample reaches the same `Triage { kind: Bug, urgent: true }`.
vLLM's reasoning is kept separate from the answer. These are **local codec
checks**, not proof that five servers enforce identical constraints or that five
models would produce this answer. The `fixture-only` model ID is deliberately
not a real model selection.

## Run the offline check

Use Rust 1.88+ and Git. This trial builds from public source. Fetch the
dependencies once before running offline. No provider credentials, model
server or LLMSerde client is needed.

Use the [four pinned source checkouts from the Rust trial](use.html#run-the-triage-example).
Alongside those directories, create `provider-contract-demo/src`. Save the
manifest below as `provider-contract-demo/Cargo.toml` and the complete program
as `provider-contract-demo/src/main.rs`.

<details><summary>Manifest and complete program · no hidden application helper</summary>

```toml
[package]
name = "provider-contract-demo"
version = "0.0.0"
edition = "2021"
rust-version = "1.88"
resolver = "3"

[dependencies]
llmserde-typed = { path = "../llmserde-typed" }
llmserde-providers = { path = "../llmserde-providers", default-features = false, features = ["openai", "anthropic", "mistral", "ollama"] }
serde = { version = "1", features = ["derive"] }
serde_json = "1"
jsonschema = { version = "0.49", default-features = false }
```

<p>The Rust type uses no coercions, defaults or custom deserializer. This example
checks the application object. For validation <strong>before and after</strong>
typed conversion, see the <a href="valid-json-is-not-an-accepted-action.html">MCP host recipe</a>.</p>

```rust
use llmserde_providers::{
    convert::{FromProviderResponse, IntoProviderRequest},
    providers::{anthropic::Anthropic, mistral::Mistral, ollama::OllamaChat,
                openai::OpenAi, vllm::Vllm},
    types::{ChatRequest, ChatResponse, Content, FinishReason, Role},
};
use llmserde_typed::{from_llm_with_report, Acceptance};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
type Error = Box<dyn std::error::Error>;

#[derive(Debug, Deserialize, Serialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum IssueKind { Bug, Feature, Question }

#[derive(Debug, Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Triage { kind: IssueKind, urgent: bool }

// Application checks: deliberately separate from provider conversion.
fn accept_triage(
    response: &ChatResponse, validator: &jsonschema::Validator,
) -> Result<Acceptance<Triage>, Error> {
    let [choice] = response.choices.as_slice() else {
        return Err("expected one choice".into());
    };
    if choice.finish_reason != Some(FinishReason::Stop)
        || choice.message.role != Role::Assistant
        || !choice.message.tool_calls.is_empty()
        || choice.message.extra.get("refusal").is_some_and(|v| !v.is_null())
    {
        return Err("not a completed text answer for this trial".into());
    }
    let Content::Text(text) = &choice.message.content else {
        return Err("expected text".into());
    };
    let parsed = from_llm_with_report::<Triage>(text, Default::default())?;
    if !validator.is_valid(&serde_json::to_value(&parsed.value)?) {
        return Err("original schema rejected the application object".into());
    }
    if parsed.value.urgent && !matches!(parsed.value.kind, IssueKind::Bug) {
        return Err("application rule: only a bug may be urgent".into());
    }
    Ok(parsed)
}

// Synthetic text replies, not live captures or model-quality measurements.
fn chat_reply(text: &str) -> Value {
    json!({"model":"fixture-only", "choices":[{
        "index":0, "finish_reason":"stop",
        "message":{"role":"assistant", "content":text}
    }]})
}
fn anthropic_reply(text: &str) -> Value {
    json!({"id":"fixture", "model":"fixture-only", "stop_reason":"end_turn",
        "content":[{"type":"text", "text":text}]})
}
fn ollama_reply(text: &str) -> Value {
    json!({"model":"fixture-only", "done":true, "done_reason":"stop",
        "message":{"role":"assistant", "content":text}})
}
fn vllm_reply(text: &str) -> Value {
    let mut reply = chat_reply(text);
    reply["choices"][0]["message"]["reasoning"] = json!("Separate reasoning.");
    reply
}

fn check<P: IntoProviderRequest + FromProviderResponse>(
    name: &str, request: &ChatRequest, schema_path: &str, native: Value,
    original: &Value, validator: &jsonschema::Validator,
) -> Result<(), Error> {
    let wire = serde_json::to_value(P::into_provider_request(request)?)?;
    assert_eq!(wire.pointer(schema_path), Some(original));
    let response = P::from_provider_response(serde_json::from_value(native)?)?;
    let parsed = accept_triage(&response, validator)?;
    let triage: Triage = parsed.value;
    let needs_review = matches!(triage.kind, IssueKind::Bug) && triage.urgent;
    assert!(needs_review);
    // The separate validator/rule checks do not rewrite the parser's report.
    assert_eq!(parsed.report.checks["schema"], "not_run");
    assert_eq!(parsed.report.checks["application_rules"], "not_run");
    println!("{name}: {triage:?}; needs_review={needs_review}");
    Ok(())
}

fn main() -> Result<(), Error> {
    let original = json!({
        "type":"object", "additionalProperties":false,
        "properties":{
            "kind":{"type":"string", "enum":["bug","feature","question"]},
            "urgent":{"type":"boolean"}
        },
        "required":["kind","urgent"]
    });
    let validator = jsonschema::options()
        .with_draft(jsonschema::Draft::Draft202012).build(&original)?;
    let request: ChatRequest = serde_json::from_value(json!({
        "model":"fixture-only", "max_tokens":256,
        "messages":[{"role":"user", "content":"Triage: Users can't sign in."}],
        "response_format":{"type":"json_schema", "json_schema":{
            "name":"triage", "strict":false, "schema":original.clone()
        }}
    }))?;
    let before = serde_json::to_value(&request)?;
    let reply = r#"{"kind":"bug","urgent":true}"#;
    let chat_schema = "/response_format/json_schema/schema";
    check::<OpenAi>("OpenAI Chat", &request, chat_schema,
        chat_reply(reply), &original, &validator)?;
    check::<Anthropic>("Anthropic", &request, "/output_config/format/schema",
        anthropic_reply(reply), &original, &validator)?;
    check::<Mistral>("Mistral", &request, chat_schema,
        chat_reply(reply), &original, &validator)?;
    check::<OllamaChat>("Ollama native", &request, "/format",
        ollama_reply(reply), &original, &validator)?;
    check::<Vllm>("vLLM", &request, chat_schema,
        vllm_reply(reply), &original, &validator)?;
    assert_eq!(serde_json::to_value(&request)?, before);
    Ok(())
}
```

</details>

From the directory containing the source checkouts, acquire dependencies once
and run locally:

```bash
cd provider-contract-demo
cargo generate-lockfile
cargo fetch --locked
cargo run --locked --offline
```

Initial dependency acquisition can use the network. With a populated cache,
`cargo generate-lockfile --offline` works too. Resolver 3 prefers dependencies
compatible with the declared Rust minimum, but is not a compatibility guarantee.
Keep the generated `Cargo.lock` to repeat the selected third-party graph;
source pins alone do not freeze it. The check prints five lines:

```text
OpenAI Chat: Triage { kind: Bug, urgent: true }; needs_review=true
Anthropic: Triage { kind: Bug, urgent: true }; needs_review=true
Mistral: Triage { kind: Bug, urgent: true }; needs_review=true
Ollama native: Triage { kind: Bug, urgent: true }; needs_review=true
vLLM: Triage { kind: Bug, urgent: true }; needs_review=true
```

### The same checks must also refuse the wrong answer

The website's `tests/verify_portability.py` executes this exact program, then
adds the controls below across all five adapters. These are verifier assertions,
not extra output from the program above. `accept_triage` is application code,
not an automatic policy supplied by the codecs.

| Control | Expected decision |
|---|---|
| Same clean triage text through each codec | Same object and structurally equal parser reports, not a byte-serialization guarantee |
| Original schema additionally requires `urgent: false` | Reject `urgent: true` at schema validation; accept the otherwise identical `false` case |
| `{"kind":"feature","urgent":true}` | Valid type and schema, but rejected by the application's “only a bug may be urgent” rule; `false` passes |
| `urgent: "yes"`, unknown enum, missing or extra field | Rejected by this `Triage` type; recorded by the parser at `deserialization` |
| Duplicate `urgent` key / two competing objects | Parser rejection at `value_policy` / `selection` respectively |
| Prose and trailing comma | Same object; extraction and normalization recorded; no repair |
| `length`, Anthropic `max_tokens`, or Ollama `done: false` without a completion reason | Refused by the application's completion guard |

The verifier also checks reasoning separation and unsupported requests. Run it
from the website checkout with the identified sibling sources and cached Cargo
dependencies: `python3 tests/verify_portability.py`.
This is local-source verification, not an anonymous registry install or live
provider test. The consumer compiles no client, HTTP transport or async runtime.

## What a provider switch still changes

**Keep the contract; evaluate the new model.** Model IDs, endpoint, credentials,
prompts, token budgets, supported modalities and generation constraints can
differ. The model may fail your unchanged checks more often—or give a
schema-valid answer that is simply wrong. This trial measures neither.

**A common shape is not universal feature support.** For example, the native
Ollama adapter rejects strict tool enforcement, and Anthropic rejects the
schema-less `JsonObject` request mode. OpenAI Responses is a separate native
protocol family, not another `ProviderClient` Chat implementation. The
[complete implementation map](ecosystem.html#provider-surfaces) includes Google,
llama.cpp, both Ollama paths and the other available surfaces; these five
fixtures are not the full support matrix.

**Retain the original schema, even when generation needs a projection.** This
small schema is passed through by these adapters. A more complex schema may
need a separate generation-facing projection; that can change its meaning.
[Inspect that change](ecosystem.html#a-projection-can-change-what-is-required)
and keep validating against your original with the validator and dialect you
choose. Neither the codec nor parser automatically performs that validation.

**Keep provider-specific evidence and lifecycle checks.** This text-only trial
is not a complete refusal policy, streaming implementation or tool-dispatch
guard. Converting native blocks can join text or serialize argument objects;
canonical output cannot restore lost source bytes. A parsing report describes
the text supplied to the parser, not every earlier provider conversion. Capture
the original response when those details matter. For example, native Ollama's
`done_reason: "stop"` maps to `Stop` even if `done` is false. The codec does not
carry `done` or top-level native extras into `ChatResponse`; no guard over that
canonical response alone can detect the contradiction. Check the native response
before conversion when those fields matter. No tool sandbox, authorization,
model rerun or external side-effect replay is provided.

## Reuse the parts, not a mandatory stack

Rust has the provider/client surfaces shown here. Python and Node expose the
standalone parser and runtime decoders, not bindings for those clients. You can
keep their existing model SDKs and use the same application-owned parsing
approach. [Choose your language →](use.html#choose-your-language)

Provider abstraction already exists in
[Instructor](https://python.useinstructor.com/integrations/) and
[LiteLLM](https://docs.litellm.ai/docs/). Switching providers does not inherently
require a complete rewrite. LLMSerde offers independently usable libraries and
inspectable contracts—not the only alternative to custom integration code.

Use the [conversion traits](https://github.com/llmserde/llmserde-providers/blob/a37bddbb9c24efdf77be5d6f1adc5d1c492e977f/src/convert/traits.rs)
or optional [Chat client](https://github.com/llmserde/llmserde-client/blob/c5b00c87c68e8a8894e389179ac2deb3734008d7/src/client.rs).
Keep application behavior in your application. Or keep your own runtime and
compare its behavior with the [portable test cases](implement.html).
