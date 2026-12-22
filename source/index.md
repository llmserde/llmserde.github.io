# Your model speaks text.<br>Your application speaks types.

<section class="hero" aria-label="From model text to application objects">
<div>
<!-- HERO_TITLE -->
<p class="lede">LLMSerde parses untrusted LLM output into typed objects with an audit report.</p>
<p>Try the forecast example offline without an API key.</p>
<p class="hero-links"><a href="getting-started.html#rust-deserialize-and-inspect">Rust →</a><a href="getting-started.html#python-compose-a-runtime-decoder">Python →</a><a href="getting-started.html#typescript-infer-from-runtime-validation">TypeScript →</a></p>
</div>
<div class="quick-install" aria-label="Install LLMSerde" role="group">
<p class="eyebrow"><a href="install.html">Install LLMSerde · 0.1.0 →</a></p>
<div><a href="install.html#rust-on-cratesio">Rust · crates.io</a>
<pre><code data-copy="typed Rust crate">cargo add 'llmserde-typed@=0.1.0'</code></pre></div>
<div><a href="install.html#python">Python · PyPI</a>
<pre><code data-copy="Python package">python -m pip install llmserde==0.1.0</code></pre></div>
<div><a href="install.html#nodejs-and-npm">Node.js · npm</a>
<pre><code data-copy="Node.js package">npm install --save-exact llmserde@0.1.0</code></pre></div>
<div><a href="install.html#debian-and-ubuntu">CLI · Set up signed APT first</a>
<pre><code data-copy="APT installation">sudo apt install llmserde-cli</code></pre></div>
</div>
</section>

<figure class="value-flow" aria-labelledby="value-flow-title">
<figcaption id="value-flow-title"><span>You ask</span> “What’s the weather in Boston for the next three days?” <a href="#from-model-arguments-to-an-mcp-tool-call">Follow the MCP call ↓</a></figcaption>
<ol class="delivery-flow">
<li><span class="step-label">01 / Model proposes arguments</span>
<pre><code>{"location":"Boston, MA","days":3}</code></pre></li>
<li><span class="step-label">02 / LLMSerde + Serde</span>
<pre><code>ForecastArgs {
  location: "Boston, MA", days: 3
}</code></pre></li>
<li><span class="step-label">03 / Your app calls the tool</span>
<pre><code>tools/call → get_forecast</code></pre>
<p>Boston, MA · 3 days</p></li>
</ol>
<p><a href="#from-model-reply-to-application-code">Boston or Rome?</a> If the model sets <code>location</code> twice, LLMSerde reports <code>duplicate_key</code> and the app skips the call.</p>
</figure>

<table class="surfaces">
<caption>What you get in each language</caption>
<thead><tr><th scope="col">Capability</th><th scope="col"><a href="getting-started.html#rust-deserialize-and-inspect">Rust</a></th><th scope="col"><a href="getting-started.html#python-compose-a-runtime-decoder">Python</a> &amp; <a href="getting-started.html#typescript-infer-from-runtime-validation">Node.js</a></th></tr></thead>
<tbody>
<tr><th scope="row">Local parsing and audit report</th><td>Included</td><td>Included</td></tr>
<tr><th scope="row">Type checks</th><td>Serde</td><td>Your runtime decoder</td></tr>
<tr><th scope="row">Provider codecs</th><td>Optional <code>llmserde-providers</code></td><td>Use your SDK</td></tr>
<tr><th scope="row">HTTP transport</th><td>Optional <code>llmserde-client</code></td><td>Use your SDK</td></tr>
</tbody>
</table>

<ol class="routes">
<li><a href="use.html">01 / Use →</a><p><a href="use.html#choose-your-language">Try it in your language</a> with captured text. See what becomes an object and what gets refused.</p></li>
<li><a href="ecosystem.html">02 / Integrate →</a><p>Find the parts your stack needs: schema tools, Rust provider codecs, streaming or optional HTTP transport. Keep application checks separate from wire formats.</p></li>
<li><a href="implement.html">03 / Implement →</a><p>Keep your own implementation. Use the plain-JSON cases to test its decisions, or implement the report contract in another language.</p></li>
</ol>

## From model reply to application code

**Which city would your app look up?** In a second example, the model
supplies `location` twice. Try the raw arguments in [Node.js](install.html#nodejs-and-npm).

```javascript
import { parseWithReport } from 'llmserde/report.js'

const raw = '{"location":"Boston","location":"Rome","days":2}'
console.log(JSON.parse(raw).location)  // Rome

const result = parseWithReport(raw)
if (result.status === 'rejected') {
  console.log(result.error.code)  // duplicate_key
}
```

By the time a validator sees the object from `JSON.parse`, Boston is gone.
LLMSerde reads the original text and rejects the duplicate before it reaches
your decoder. The [MCP host](#from-model-arguments-to-an-mcp-tool-call) sends
no forecast request.

**Try the three-day forecast** in [Rust](getting-started.html#rust-deserialize-and-inspect),
[Python](getting-started.html#python-compose-a-runtime-decoder) or
[TypeScript](getting-started.html#typescript-infer-from-runtime-validation).
Each quickstart turns the arguments into `ForecastArgs`, then shows what
happens when the model writes `"three"` instead of `3` or repeats `days`.
The quickstarts run locally and stop before calling a tool.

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

A separate Rust example checks issue classifications across OpenAI Chat,
Anthropic, Mistral, native Ollama and vLLM adapters. A schema-valid object
can still fail the same application rule on all five. No model account
needed to try the example. Python and Node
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

In the [Rust host recipe](https://github.com/llmserde/llmserde-client/tree/8b936128f0b167a1deadf50c0ed981c5ad008c18/recipes/mcp-host),
the three-day Boston request reaches `get_forecast` once. The host checks
that the model finished, parses the arguments with LLMSerde and runs a
separate schema check. It builds `ForecastArgs` and checks the serialized
arguments again before sending `tools/call`.

**What about a 30-day forecast?** The model proposes
`{"location":"Boston","days":30}`. Parsing succeeds. Rust can store `30`
in a `u8`, but the tool accepts only 1 to 14 days. The host rejects
`/days` before typed conversion. No tool call goes out.

The host’s [`NativeStrict` argument profile](valid-json-is-not-an-accepted-action.html#the-same-evidence-can-support-different-policies)
can refuse extraction or normalization that the [general parser](use.html#run-the-triage-example) permits.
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

Both objects in this reply are valid JSON. The default policy rejects the
ambiguous reply before checking either object against your type.

<!-- HOME_FIXTURE -->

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
