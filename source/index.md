# Your model speaks text.<br>Your application speaks types.

<section class="hero" aria-label="From model text to application objects">
<div>
<!-- HERO_TITLE -->
<p class="eyebrow identity">LLMSerde · Parsing, schemas &amp; provider protocols.</p>
<p class="lede">Get application objects from model output.</p>
<p class="source-status">Rust libraries 0.1.0 are on crates.io. <a href="install.html#debian-and-ubuntu">The CLI is available via APT.</a> <a href="install.html#python">LLMSerde 0.1.0 for Python is on PyPI.</a> <a href="getting-started.html#typescript-infer-from-runtime-validation">Build the Node.js addon from source.</a> <a href="use.html#run-the-triage-example">Try the Rust example with Cargo →</a></p>
<p>Choose what your application accepts—and keep a record of why. LLMSerde parses model text into your own types and records what it extracted, normalized or refused. Separate schema tools and Rust provider codecs let you reuse your application checks across supported providers.</p>
<p class="hero-links"><a href="use.html#choose-your-language">Try it in your language →</a><a href="#from-model-reply-to-application-code">See it in code ↗</a></p>
<p class="caption">Keep your SDK. Parsing supplied text needs no model call, provider account or hosted LLMSerde service.</p>
</div>
<figure class="dependency-map value-flow" aria-labelledby="value-flow-title">
<h2 id="value-flow-title">A reply your code can work with.</h2>
<p>An issue arrives: “Users can't sign in.”</p>
<ol class="delivery-flow">
<li><span class="step-label">01 / Your model proposes a triage</span><pre><code>Suggested triage:
{"kind":"bug","urgent":true,}</code></pre></li>
<li><span class="step-label">02 / Your code receives its object</span><code>Triage { kind: Bug, urgent: true }</code><p>Your enum. Your boolean. Your code can flag it for review.</p></li>
<li><span class="step-label">03 / You can see the conversion</span><p>One object extracted. Trailing comma normalized. No recovery used. The report records both operations.</p></li>
</ol>
<figcaption>Illustrative model reply, checked locally. LLMSerde parses the classification; it does not decide whether the issue is really a bug.</figcaption>
</figure>
</section>

<p class="contract-line">The model proposes. The application owns its contract.</p>

<ol class="routes">
<li><a href="use.html">01 / Use →</a><p>Application authors. Try captured text in Rust, Python or TypeScript. See what becomes an object and what gets refused.</p></li>
<li><a href="ecosystem.html">02 / Integrate →</a><p>Find the parts your stack needs: schema tools, Rust provider codecs, streaming or optional HTTP transport. Keep application checks separate from wire formats.</p></li>
<li><a href="implement.html">03 / Implement →</a><p>Keep your own implementation. Use the plain-JSON cases to test its decisions, or implement the report contract in another language.</p></li>
</ol>

## From model reply to application code

You are building an assistant that triages issues like “Users can't sign in.”
Your model proposes a classification. Your application needs an enum and a
boolean it can actually use. With the illustrative reply above:

```rust
#[derive(Debug, serde::Deserialize)]
#[serde(rename_all = "snake_case")]
enum IssueKind { Bug, Feature, Question }

#[derive(Debug, serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct Triage { kind: IssueKind, urgent: bool }

let reply = r#"Suggested triage:
{"kind":"bug","urgent":true,}"#;
let parsed = llmserde_typed::from_llm_with_report::<Triage>(
    reply, Default::default(),
)?;
let triage: Triage = parsed.value;
let needs_review = matches!(triage.kind, IssueKind::Bug) && triage.urgent;
assert!(needs_review);
```

`triage` is the application's Rust object. `parsed.report` records
`extract_candidate` and `syntax_normalization`: the default parsing policy
permits both. **You can distinguish the model's reply from the parser's work.**
The report identifies observed operations, not every character edit or internal
decoder effect; it does not prove preservation.

Change `urgent` to `"yes"`: no `Triage` is returned. Supply two competing
objects: the default policy refuses to choose. These are different failures,
with different recorded stages. No model retry is needed to inspect them.

[Run this example and inspect the decisions →](use.html#run-the-triage-example)

**Already getting typed objects from your SDK?** That is useful, and not unique
to LLMSerde. Reach for this parser when you need a repeatable decision about
supplied text: which candidate was selected, what was normalized, and why a
value was refused. If strict JSON parsing and validation meet your needs, you
may not need it. If your SDK has already decoded the reply, validate that object
directly; re-serializing it cannot recover discarded source evidence.

[Compare named responsibilities: SDK helpers, BAML and json_repair →](use.html#compare-responsibilities)

## Start with your language

Keep your SDK. Rust returns your Serde type. Python and Node compose runtime
validation in their own languages; their native type semantics differ.

<ul class="language-list">
<li><a href="getting-started.html#rust-deserialize-and-inspect">Rust <span>Deserialize into your struct</span></a></li>
<li><a href="getting-started.html#python-compose-a-runtime-decoder">Python <span>Validate into your dataclass</span></a></li>
<li><a href="getting-started.html#typescript-infer-from-runtime-validation">TypeScript / Node <span>Return a runtime-checked object</span></a></li>
<li><a href="getting-started.html#inspect-a-cli-result">CLI <span>Inspect captured JSON text in your shell</span></a></li>
</ul>

## Change the provider. Keep the application contract.

Keep what your application accepts in your own code. In Rust, for supported
Chat paths, `llmserde-providers` translates requests and replies;
the optional `llmserde-client` handles HTTP. Your types, original JSON Schema,
validator and acceptance checks stay in your code.

The same triage contract can check replies decoded through OpenAI Chat,
Anthropic, Mistral, native Ollama and vLLM adapters. One application function;
five wire adapters. A schema-valid object can still fail the same application
rule on all five. No model account needed to try the example. Python and Node
provide parsing and runtime decoders, not bindings for these codecs or clients.

[Run the same contract through five adapters →](provider-contract.html)

The example uses synthetic replies. Before you switch models, check the
[provider compatibility matrix](compatibility.html) for the tested behavior,
known limits and checks that still need a live deployment.

## Where LLMSerde fits

**Not one all-in-one validator. Not an agent framework.** The parser handles
supplied text. Schema tools prepare a separate generation-facing projection.
Provider codecs interpret messages and streams. The optional client sends
requests. You choose the components; your application keeps validation,
conversation state, retries and permission to act.
[See the libraries and their boundaries →](ecosystem.html#repository-responsibilities)

**Already using structured outputs? Keep them.**
[Generation constraints](guarantees.html)
help shape a response. [Pydantic](https://docs.pydantic.dev/latest/concepts/models/)
checks application objects. [Instructor](https://python.useinstructor.com/architecture/)
coordinates generation, validation and retries. LLMSerde's parsing component
fits between supplied text and your decoder; it is not a reason to replace your stack.

**Have your own parser or SDK? Test it too.** The acceptance envelopes and
provider corpus are documented JSON contracts, not tests reserved for the Rust
implementation. A second implementation can expose a disagreement without
adopting LLMSerde's runtime. That is the shared layer this project is building.
[Bring your implementation →](implement.html)

## From model arguments to an MCP tool call

**A model proposed a tool call. Should your host send it?** The
[executable host recipe](https://github.com/llmserde/llmserde-client/tree/8b936128f0b167a1deadf50c0ed981c5ad008c18/recipes/mcp-host)
keeps the tool's original `inputSchema`, not just its provider-facing projection.
The host checks completion and parsing policy, runs a separate schema check,
converts to its Rust type, and revalidates the object intended for dispatch
before sending `tools/call`.

Its [`NativeStrict` argument profile](valid-json-is-not-an-accepted-action.html#the-same-evidence-can-support-different-policies)
can refuse extraction or normalization that the triage example permits.
**The application decides what is acceptable for the job.**

[Follow the checks and replay this case →](valid-json-is-not-an-accepted-action.html)

This is one offline Rust recipe using `rmcp 3.13.0` and a synthetic fixture, not a
live model response and not a shipped MCP adapter. The host performs schema
validation and dispatch; the parser report keeps `checks.schema: not_run`.

## Valid is not accepted.

Parsing, schema validation and permission to act are separate decisions.
Your type or decoder defines the object. Your original schema and application
rules define additional checks. LLMSerde reports the parsing decision;
it does not automatically run those other checks or certify the model's answer.
[See who owns each check →](use.html#own-the-contract-at-each-step)

## See what happened between text and object

Two JSON objects can each be valid and still leave the reply ambiguous: which
one should your application accept? The default policy refuses to choose, before trying
either against your type, so a type check cannot quietly pick whichever object
happens to fit. Open the report to see the decision and the checks that never ran.

<details><summary>Two candidates, no silent choice · inspect the reference report</summary>

<!-- HOME_FIXTURE -->

</details>

[Inspect ambiguity, duplicate keys and recovery →](examples.html#competing-candidates)

Keep a captured input and identify the parser, configuration and decoder; you
can recheck that decision without asking the model again.
[Turn a troublesome reply into a reproducible case →](examples.html#reproduce-or-challenge-the-result)

## A contract, with boundaries.

Rust, Python and Node are the implemented language surfaces. A C ABI for more
languages is proposed, **not shipped**. Captured-input replay reruns identified
checks; it does not replay or undo the real tool action. One maintainer;
MIT OR Apache-2.0. [Read the contract →](contract.html) · [Browse the RFCs →](rfcs/index.html)

Local or hosted models: keep your SDK, or choose an optional Rust adapter and client.
[Implemented surfaces and their limits →](ecosystem.html#provider-surfaces)
· [Available components and the proposal →](ecosystem.html#repository-responsibilities)
· [Evidence and its scope →](evidence.html)
