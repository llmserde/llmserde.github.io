# Your model speaks text.<br>Your application speaks types.

<section class="hero" aria-label="From model text to application objects">
<div>
<!-- HERO_TITLE -->
<p class="lede">LLMSerde parses untrusted LLM output into typed objects with an audit report.</p>
<p>Inspect what changed and replay a saved reply without another model call.</p>
<p class="hero-links"><a href="#try">Try a reply ↓</a><a href="getting-started.html#rust-deserialize-and-inspect">Rust →</a><a href="getting-started.html#python-compose-a-runtime-decoder">Python →</a><a href="getting-started.html#typescript-infer-from-runtime-validation">TypeScript →</a></p>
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

<section class="parse-demo" id="try" aria-labelledby="try-title">
<header id="value-flow-title" class="demo-header">
<h2 id="try-title">From model reply to JSON</h2>
<p class="demo-local">LLMSerde 0.1.0 · Recorded result</p>
<label class="demo-pick" hidden>Example
<select id="sample">
<option value="tags">Prose + trailing comma</option>
<option value="plain">Prose + valid JSON</option>
<option value="clean">Clean JSON</option>
<option value="dupe">Duplicate key</option>
<option value="two">Competing values</option>
<option value="truncated">Truncated JSON</option>
<option value="custom">Your own reply</option>
</select></label>
</header>
<div class="demo-grid">
<div>
<label class="step-label" for="raw">01 / Raw reply</label>
<textarea id="raw" rows="2" readonly spellcheck="false" autocorrect="off" autocomplete="off" autocapitalize="off" aria-describedby="hint" placeholder="Paste model output here">Suggested tags:
{"tags":["rust","json"],}</textarea>
<p id="hint">Example reply · No API key needed</p>
</div>
<div>
<span class="step-label" id="out-title">02 / JSON for your app</span>
<pre aria-labelledby="out-title"><code id="value">{"tags":["rust","json"]}</code></pre>
<p id="summary">One object selected. No recovery.</p>
</div>
<div>
<span class="step-label">03 / Audit report</span>
<p class="ruling" id="ruling" aria-live="polite">Accepted</p>
<p id="changes">Extracted the object and normalized its syntax.</p>
<p id="syntax">Original syntax failed. Effective syntax passed.</p>
</div>
</div>
<div id="demo-notice" hidden role="status"></div>
<div class="demo-insight" hidden>
<button id="comma" type="button">Remove the comma</button>
<span id="insight">The two replies produce the same JSON. Compare their reports.</span>
</div>
<div class="demo-act" hidden>
<button type="button" class="primary" id="replay">Replay</button>
<button type="button" id="save" title="Downloads the raw reply, options, parser identity and expected result">Save test</button>
<button type="button" id="load">Load test</button>
<input id="file" type="file" accept=".json,application/json" hidden>
<button type="button" id="suite">Run 18 conformance cases</button>
</div>
<p class="demo-status" id="outcome" role="status" hidden></p>
<details id="full"><summary>Inspect the complete JSON result <span>acceptance-report/0.1</span></summary>
<p>LLMSerde returns a value or an error alongside the report. This example parses a JSON value. It leaves schema, application type and business rules to your app.</p>
<pre><code id="full-json"><!-- DEMO_RESULT --></code></pre>
<button id="export" hidden type="button">Download result</button>
</details>
<details id="checks" hidden><summary id="check-summary">Conformance results</summary>
<p>Each comparison includes the entire value or error and report, using the policy for that case. The expected JSON comes from the <a href="../contract/expected-envelopes.json">reviewed reference envelopes</a>. A match covers that input and configuration only.</p>
<ul id="results"></ul>
</details>
<p class="demo-foot"><a href="#from-model-reply-to-application-code">Send JSON in and get JSON back ↓</a> <a href="#test-the-same-reply-twice">How replay works ↓</a></p>
<noscript><p>This is a recorded parser result. Enable JavaScript and WebAssembly to test your own replies in this browser.</p></noscript>
</section>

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

Your app asks a model to tag a document. The SDK returns text with an introduction
and a trailing comma. Your app passes that text to LLMSerde and reads
`status` before using the result.

The [CLI](install.html#try-the-cli) accepts one JSON record per line.
The app supplies an ID and puts the **original model text** in `text`.

```json
{"id":"r42","text":"Suggested tags:\n{\"tags\":[\"rust\",\"json\"],}"}
```

Save that line as `replies.jsonl` and run the installed CLI.

```bash
llmserde-cli batch --file replies.jsonl
```

The CLI writes one JSON record per line. Here, `result.value` contains
`{"tags":["rust","json"]}`. The app can store `result.report` with the
decision. A rejected record has an error and a partial report. It has no
value to pass downstream.

<details><summary>Inspect the complete output for r42</summary>

```json
<!-- BATCH_RESULT -->
```

</details>

To run the same check in a [Python application](install.html#python), pass
the reply directly to the library. Your existing SDK handles the model call.

```python
import json
import llmserde

def process(record):
    result = llmserde.parse_with_report(record["text"], capture_error_input=False)
    return {"id": record["id"], "result": result}

record = {"id": "r42", "text": 'Suggested tags:\n{"tags":["rust","json"],}'}
print(json.dumps(process(record)))
```

**What was checked?** The parser selected bytes `[16, 41)` of the UTF-8 reply.
The candidate failed the original syntax check. After normalization it
passed. The report lists `extract_candidate` and `syntax_normalization`.
The application still needs to check that `tags` is an array of strings
if it requires that shape. [Read the contract →](contract.html#the-acceptance-envelope)
· [Try a typed Rust example →](use.html#run-the-triage-example)

## Test the same reply twice

**Replay** reruns the parser with the original text, build and options,
then compares the full result. **Save test** downloads those inputs and the complete
result as a JSON file for a regression test. **Load test** reruns a saved
case and compares every field. The file includes the raw reply. Use
non-sensitive examples and keep saved files private.

**Conformance** compares the parser with the contract’s reviewed expectations.
Replay tells you whether a decision changed. These cases tell you whether it
agrees with the reference for that input and policy.
[Run the 18 cases](#try) or [inspect a reference case](examples.html#normalized).

[Recheck captured output](reproduce.html#recheck-captured-output) ·
[Compare Rust, Python and Node](reproduce.html#replay-the-acceptance-contract-envelopes) ·
[Evidence and limits](evidence.html)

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

The parser handles supplied text. Schema tools prepare a separate generation-facing projection.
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

<span id="from-model-arguments-to-an-mcp-tool-call"></span>

## Valid is not accepted.

Parsing, schema validation and permission to act are separate decisions.
Your type or decoder defines the object. Your original schema and application
rules define additional checks. LLMSerde reports the parsing decision;
it does not automatically run those other checks or certify the model's answer.
[See who owns each check →](use.html#own-the-contract-at-each-step)
· [Follow a tool call through an MCP host →](valid-json-is-not-an-accepted-action.html)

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
