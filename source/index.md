# Your model speaks text.<br>Your application speaks types.

<section class="hero" aria-label="From model text to application objects">
<div>
<!-- HERO_TITLE -->
<p class="lede">LLMSerde parses untrusted LLM output into typed objects with an audit report.</p>
<p>Keep your SDK. Pass in the raw reply and get a value or a rejection you can reproduce.</p>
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
<option value="tags">Trailing comma</option>
<option value="plain">Text before JSON</option>
<option value="clean">Clean JSON</option>
<option value="fenced">JSON in Markdown</option>
<option value="wrongType">Tags as a string</option>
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
<p id="summary">Selected UTF-8 bytes [16, 41).</p>
</div>
<div>
<span class="step-label">03 / Audit report</span>
<p class="ruling" id="ruling" aria-live="polite">Accepted</p>
<p id="changes">Extracted the object and normalized its syntax.</p>
<p id="syntax">Syntax failed → passed · Schema not run</p>
</div>
</div>
<div id="demo-notice" hidden role="status"></div>
<div class="demo-insight" hidden>
<button id="comma" type="button">Remove the comma</button>
<span id="insight">The tags stay the same. Watch the syntax check change.</span>
</div>
<div class="demo-act" hidden>
<button type="button" class="primary" id="replay" title="Run the same reply again with this parser and these options">Replay</button>
<button type="button" id="save" title="Downloads the raw reply, options, parser identity and expected result">Save test</button>
<button type="button" id="load">Load test</button>
<input id="file" type="file" accept=".json,application/json" hidden>
<button type="button" id="suite">Run 18 conformance cases</button>
</div>
<p class="demo-status" id="outcome" role="status" hidden></p>
<details id="full"><summary>Inspect the complete JSON result <span>acceptance-report/0.1</span></summary>
<p>The result pairs a value or an error with the report. This demo parses JSON. Your application checks the type, schema and business rules.</p>
<p>In 0.1.0, <code>extract_candidate</code> means the parser selected part of the reply. <code>was_extracted</code> is true only for a Markdown code fence. A trailing comma counts as <code>syntax_normalization</code>. The <code>was_repaired</code> flag tracks truncation repair.</p>
<pre><code id="full-json"><!-- DEMO_RESULT --></code></pre>
<button id="export" hidden type="button">Download result</button>
</details>
<details id="checks" hidden><summary id="check-summary">Conformance results</summary>
<p>Each comparison includes the entire value or error and report, using the policy for that case. The expected JSON comes from the <a href="../contract/expected-envelopes.json">reviewed reference envelopes</a>. A match covers that input and configuration only.</p>
<ul id="results"></ul>
</details>
<p class="demo-foot"><a href="#from-model-reply-to-application-code">Test this reply in your app ↓</a> <a href="#test-the-same-reply-twice">Save and replay a test ↓</a></p>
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
<li><a href="use.html">01 / Use →</a><p><a href="use.html#choose-your-language">Try it in your language</a> with a saved reply. Check the fields your app needs.</p></li>
<li><a href="ecosystem.html">02 / Integrate →</a><p>Use Rust provider codecs, streaming or HTTP transport with your existing application checks.</p></li>
<li><a href="implement.html">03 / Implement →</a><p>Compare your parser with the reference cases. Bring a reply where the two disagree.</p></li>
</ol>

## From model reply to application code

A document search app asks a model for tags. After a prompt change, the model
starts adding a trailing comma. The search index still gets the same tags.
A test that checks only the tags misses the change.

To find out which replies needed normalization, keep the original text
alongside a document ID. Save this line as `replies.jsonl`.

```json
{"id":"r42","text":"Suggested tags:\n{\"tags\":[\"rust\",\"json\"],}"}
```

Run the [CLI](install.html#try-the-cli) locally. Each line produces one result.

```bash
llmserde-cli batch --file replies.jsonl
```

For document `r42`, the parser picked UTF-8 bytes `[16, 41)`. The tags are in
`result.value`. The report records `extract_candidate` and `syntax_normalization`.
To track changes across prompts, count replies with that second operation.
Both versions of this reply have the same `accepted` status.

<details><summary>Inspect the complete output for r42</summary>

```json
<!-- BATCH_RESULT -->
```

</details>

**What if the model returns `{"tags":"rust"}`?** Try “Tags as a string” in
[the demo](#try). The JSON parses. The index needs a list of strings.
In [Python](install.html#python), pass that requirement as a decoder.

```python
import llmserde

def decode_tags(value):
    if not isinstance(value, dict) or not isinstance(value.get("tags"), list):
        raise ValueError("Expected an object with a tags array")
    if not all(isinstance(item, str) for item in value["tags"]):
        raise ValueError("Expected string tags")
    return value["tags"]

def read_reply(text):
    return llmserde.parse_with_report(text, decoder=decode_tags, capture_error_input=False)

reply = 'Suggested tags:\n{"tags":["rust","json"],}'
result = read_reply(reply)
assert result["status"] == "accepted"
assert result["value"] == ["rust", "json"]
assert read_reply('{"tags":"rust"}')["error"]["code"] == "application_type_rejected"
```

With a duplicate key the parser stops before the decoder runs. With a string
in place of the array the decoder runs and refuses it. Look at
`report.checks.application_type` to distinguish `not_run` from `failed`.

[Run all four tagger tests](https://github.com/llmserde/llmserde-bindings/blob/main/recipes/tests/test_tags.py)
· [Try a typed Rust example](use.html#run-the-triage-example)
· [Read the report fields](contract.html#the-acceptance-envelope)

## Test the same reply twice

**Replay** repeats the current parse without calling a model. **Save test**
downloads the text, options, parser identity and expected result.
The file includes the raw reply. Keep it private.
**Load test** checks every field against the saved result using the same build
and options. For library upgrades, keep the input and the assertions that
matter to your app in your own test suite.

**Conformance** checks 18 inputs against the contract’s reviewed expectations.
Each case has its own policy. [Run the cases](#try) or
[inspect one example](examples.html#normalized).

[Recheck captured output](reproduce.html#recheck-captured-output) ·
[Compare Rust, Python and Node](reproduce.html#replay-the-acceptance-contract-envelopes) ·
[Evidence and limits](evidence.html)

**Already getting typed objects from your SDK?** If your SDK has already decoded the reply, validate that object
directly. Re-encoding it cannot recover a duplicate key that was discarded.
LLMSerde helps when you still have the original text and want to explain a decision.

[Compare SDK helpers, BAML and json_repair →](use.html#compare-responsibilities)

## Start with your language

For Rust, start with `llmserde-typed` to deserialize into a Serde type.
The `llmserde` crate also exposes the underlying parser and streaming APIs.
Python and Node use runtime validation in their own languages.

<ul class="language-list">
<li><a href="getting-started.html#rust-deserialize-and-inspect">Rust <span>Deserialize into your struct</span></a></li>
<li><a href="getting-started.html#python-compose-a-runtime-decoder">Python <span>Validate into your dataclass</span></a></li>
<li><a href="getting-started.html#typescript-infer-from-runtime-validation">TypeScript / Node <span>Return a runtime-checked object</span></a></li>
<li><a href="getting-started.html#inspect-a-cli-result">CLI <span>Inspect captured JSON text in your shell</span></a></li>
</ul>

## Change the provider. Keep the application contract.

Only a bug can be urgent in this issue tracker. A feature request marked
urgent can pass the schema and still fail that rule. The Rust example runs
both an urgent and an ordinary feature request through OpenAI Chat, Anthropic,
Mistral, native Ollama and vLLM adapters. The example uses synthetic replies.

[Run the same checks through five adapters →](provider-contract.html)

The [compatibility matrix](compatibility.html) separates observed behavior
from checks that still need a live deployment. Python and Node use your SDK
for provider requests and transport.

## Where LLMSerde fits

[Structured outputs](guarantees.html) help constrain generation.
[Instructor](https://python.useinstructor.com/architecture/) coordinates
generation, validation and retries. When you receive text, LLMSerde can select
a JSON value before a decoder such as [Pydantic](https://docs.pydantic.dev/latest/concepts/models/)
checks its fields.

[Choose the components you need](ecosystem.html#repository-responsibilities)
· [Test your own parser](implement.html)

<span id="from-model-arguments-to-an-mcp-tool-call"></span>

## Valid is not accepted.

A model can propose a well-formed tool call that the user has no permission
to make. Your app checks the original schema, applies its rules and decides
whether to act. A parse report records only the checks that ran.

[See who owns each check](use.html#own-the-contract-at-each-step)
· [Follow a tool call through an MCP host](valid-json-is-not-an-accepted-action.html)

## See what happened between text and object

Both objects in this reply are valid JSON. The default policy refuses to
guess which one the model intended, even if only one fits your type.

<!-- HOME_FIXTURE -->

[Inspect ambiguity, duplicate keys and recovery →](examples.html#competing-candidates)

If you find a surprising decision, reduce it to a synthetic reply. Include
the parser version, options, expected result and observed error code.
[Reproduce a case](examples.html#reproduce-or-challenge-the-result)
· [Report a discrepancy](https://github.com/llmserde/llmserde/issues/new/choose)

## A contract, with boundaries.

Rust, Python and Node support `acceptance-report/0.1`. A C ABI for more
languages is proposed and **not shipped**. Replay checks captured input.
It does not replay or undo the real tool action.

One maintainer · MIT OR Apache-2.0 · [Contract](contract.html) · [RFCs](rfcs/index.html)
· [Provider support](ecosystem.html#provider-surfaces) · [Evidence](evidence.html)
