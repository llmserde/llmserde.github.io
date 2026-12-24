# Your objects.

<p class="eyebrow">01 / Application authors</p>

<p class="lede">Try the reply you already have. Get an object your code can use, and see why another reply gets refused.</p>

Start with captured text, not another request to the model. Nothing here needs
a provider account or MCP. You can evaluate the parsing boundary without
changing how your application calls an LLM.

Less cleanup code between model replies and application objects. When you also
need to change providers, [reuse the contract across supported adapters](provider-contract.html)
without folding provider logic into your application checks.

## Choose your language

<ul class="language-list">
<li><a href="#one-object-one-report">Rust <span>Try the issue-triage object and its refusal cases</span></a></li>
<li><a href="getting-started.html#python-compose-a-runtime-decoder">Python <span>Construct a dataclass with a checked runtime decoder</span></a></li>
<li><a href="getting-started.html#typescript-infer-from-runtime-validation">TypeScript / Node <span>Return an object from runtime validation</span></a></li>
<li><a href="getting-started.html#inspect-a-cli-result">CLI <span>Inspect captured JSON text in your shell</span></a></li>
</ul>

Already use a validator? [Compose Pydantic or Zod](getting-started.html#use-your-existing-runtime-validator).
Python and TypeScript annotations validate nothing by themselves; the decoder
you supply does. Those guides use a separate tool-argument example, with their
own setup and rejection checks.

<p class="source-status">Rust libraries 0.1.0 are on crates.io. <a href="install.html#python">LLMSerde 0.1.0 for Python is on PyPI.</a> <a href="install.html#nodejs-and-npm">Install LLMSerde for Node.js.</a> <a href="#run-the-triage-example">Try the Rust example with Cargo →</a></p>

## One object, one report

The issue-triage assistant declares three possible issue kinds and a real
boolean. The program below checks three replies. Before you install anything,
here is what you should observe:

1. **A usable object.** The reply below includes prose and a trailing comma.
   It becomes a `Triage` that application code flags for review. The report
   records extraction and normalization, with no opt-in recovery.
2. **A refused type mismatch.** Change `urgent` from `true` to `"yes"`.
   No `Triage` is returned; the report locates the failure at deserialization.
3. **No silent choice.** Supply two competing objects. The default policy
   returns `ambiguous_candidates`, before either is tried against the type.

The assertions fail if those expected decisions change. No issue is created
and no tool is called. Parsing a classification does not establish that the
classification is right. [Go to the runnable program →](#run-the-triage-example)

### Same type, different decisions

Hold the type and default policy fixed; change only the text:

| Input | Result with the default policy |
|---|---|
| `{"kind":"bug","urgent":true}` | A `Triage`; no extraction or normalization needed |
| The `Suggested triage` reply with a trailing comma | The same field values; extraction and normalization recorded |
| `{"kind":"bug","urgent":"yes"}` | Rejected at deserialization; a string is not the declared boolean |
| `{"kind":"bug","urgent":true,"urgent":false}` | Duplicate key refused before deserialization |
| `{"kind":"bug","urgent":true} {"kind":"question","urgent":false}` | `ambiguous_candidates`; no silent choice between objects |

This is the useful difference from a helper that only hands back a value: your
application can distinguish an accepted parse, visible normalization and a
refused proposal. A custom implementation can make these decisions too;
LLMSerde gives you a reusable implementation and a versioned report contract.

### Run the triage example

Use **Rust 1.88+**. Create a small project with
[`llmserde-typed` 0.1.0](https://crates.io/crates/llmserde-typed/0.1.0)
and Serde. Cargo downloads dependencies on the first run. The program itself
needs no client, CLI, bindings, model server or provider account.

```bash
cargo new --bin triage-demo
cd triage-demo
cargo add 'llmserde-typed@=0.1.0'
cargo add serde --features derive
```

<details><summary>Alternative setup using four pinned Git checkouts</summary>

To run the same program against the checked source revisions, skip the Cargo
setup above. Start in a new directory with Git installed.

```bash
mkdir llmserde-trial
cd llmserde-trial
git clone https://github.com/llmserde/llmserde.git
git -C llmserde checkout --detach 46c2d8de99c0f3764519215c37d1ddd41b83ac1a
git clone https://github.com/llmserde/llmserde-typed.git
git -C llmserde-typed checkout --detach 3ba99f641fcb48fde2f007c0ddb0986c78515009
git clone https://github.com/llmserde/llmserde-providers.git
git -C llmserde-providers checkout --detach 9a772fe13f0c9cf45cf25f31441b646fd666964d
git clone https://github.com/llmserde/llmserde-jsonschema.git
git -C llmserde-jsonschema checkout --detach 5414f2de7d52ad9ee764d1b76f7cbecde501a4c4
mkdir -p triage-demo/src
cd triage-demo
```

The source manifests reference the providers and schema repositories as optional
path dependencies. Cargo needs those manifests present to resolve this checkout;
the trial does not enable or compile those optional components.

Already have those checkouts? Create `triage-demo/src` beside them. In
`triage-demo`, save this as `Cargo.toml` for the source build.

```toml
[package]
name = "triage-demo"
version = "0.0.0"
edition = "2021"
rust-version = "1.88"
resolver = "3"

[dependencies]
llmserde-typed = { path = "../llmserde-typed" }
serde = { version = "1", features = ["derive"] }
```

Resolver 3 prefers dependencies compatible with the declared Rust minimum.

</details>

For either setup, replace the contents of `src/main.rs` with this program.

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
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

    println!("Triage: {:?}, urgent={}", triage.kind, triage.urgent);
    println!("Needs review: {needs_review}");
    println!("Operations: {}", parsed.report.transformations["operations"]);
    assert_eq!(parsed.report.transformations["operations"][0]["code"], "extract_candidate");
    assert_eq!(parsed.report.transformations["operations"][1]["code"], "syntax_normalization");
    assert_eq!(parsed.report.disposition, "accepted");
    assert_eq!(parsed.report.checks["schema"], "not_run");
    assert_eq!(parsed.report.preservation["status"], "unknown");

    let refusal = llmserde_typed::from_llm_with_report::<Triage>(
        r#"{"kind":"bug","urgent":"yes"}"#, Default::default(),
    ).unwrap_err();
    assert_eq!(refusal.error["stage"], "deserialization");
    println!("Wrong boolean: rejected at deserialization");

    let ambiguous = llmserde_typed::from_llm_with_report::<Triage>(
        r#"{"kind":"bug","urgent":true} {"kind":"question","urgent":false}"#,
        Default::default(),
    ).unwrap_err();
    assert_eq!(ambiguous.error["code"], "ambiguous_candidates");
    assert_eq!(ambiguous.report.checks["deserialization"], "not_run");
    println!("Two objects: ambiguous_candidates, deserialization not_run");
    Ok(())
}
```

Fetch dependencies once. This step can use the network. Keep the generated
`Cargo.lock` to repeat the trial with the same dependency versions.

```bash
cargo generate-lockfile
cargo fetch --locked
```

With dependencies already cached, `cargo generate-lockfile --offline` also
works. Run the trial without network access:

```bash
cargo run --locked --offline
```

The first two output lines are:

```text
Triage: Bug, urgent=true
Needs review: true
```

The operations line lists `extract_candidate` and `syntax_normalization`, each
with a span in the original text. The next two lines confirm the rejected
boolean and the ambiguous reply. This fixture contains a trailing comma; normalization
is permitted by the default policy and does not count as opt-in truncation
recovery. No issue is created, no tool is called and no model is contacted.
Re-running the same input with the same sources and configuration rechecks the
parsing decision; it does not ask for a new classification.

The pinned source setup uses
[typed `3ba99f6`](https://github.com/llmserde/llmserde-typed/blob/3ba99f641fcb48fde2f007c0ddb0986c78515009/src/lib.rs)
over [core `46c2d8d`](https://github.com/llmserde/llmserde/blob/46c2d8de99c0f3764519215c37d1ddd41b83ac1a/src/acceptance.rs).

The report identifies the observed candidate span and pipeline operations, not
every character edit or internal decoder effect. It does not run your JSON
Schema, business rules or provider-completion check. Those stay yours; unrun
checks remain visible instead of becoming an overall “everything passed.”

## Decide what your application permits

Defaults permit extraction and syntax normalization but reject ambiguity and
truncation. Decide what is appropriate for this job:

| Decision | Default | Your control |
|---|---|---|
| Two JSON candidates in the text | Rejected as `ambiguous_candidates` | `candidate_selection: first` or `last`, recorded in the report |
| Prose or fences around the value | Extracted and recorded with its span | Refuse extraction from the report evidence, as the MCP host recipe's [`NativeStrict` profile](valid-json-is-not-an-accepted-action.html#the-same-evidence-can-support-different-policies) does |
| Trailing comma, comment, BOM | Normalized and recorded | Read `checks.original_syntax` to know the text was not strict JSON |
| Truncated value | Rejected | Rust/report policy `repair_truncated`, which marks the result `recovered` |
| Duplicate keys, unsafe integers | Rejected before your type sees the value | None; these are interoperability rules of the contract |
| Original JSON Schema | Not run by the parser | Validate the value yourself with the validator and dialect you trust |

[Compare five reference decisions with their complete envelopes →](examples.html)
· [The clauses behind each rule →](rfcs/0004-acceptance-report.html)

Option spelling follows the API: Python uses `repair_truncation`, Node uses
`repairTruncation`, and Rust/report policy uses `repair_truncated`.

## Own the contract at each step

<dl class="ownership-list">
<div><dt>Your objects</dt><dd>Supply the Rust type or runtime decoder your application uses. Compose your existing validator through the <a href="getting-started.html#use-your-existing-runtime-validator">Pydantic or Zod recipes</a>.</dd></div>
<div><dt>Your schema</dt><dd>Keep the original JSON Schema and your chosen validator. A provider-facing projection is a separate artifact; it does not replace the contract you check locally. <a href="guarantees.html">Follow the original schema →</a></dd></div>
<div><dt>Your policy</dt><dd>Choose candidate selection and opt-in recovery. Use the report to decide whether an accepted parse meets your application's rules. <a href="examples.html">Compare the decisions →</a></dd></div>
<div><dt>Your evidence</dt><dd>Retain captured input and identify the parser, configuration, decoder and validator. Rerun their checks without another model request. <a href="reproduce.html#recheck-captured-output">Recheck captured output →</a></dd></div>
</dl>

## Try a reply from your application

Keep your SDK and run both paths offline on the same saved replies. Include
a clean reply, one your application rejected and one you had to investigate.
Use non-sensitive text from **before** the first JSON decode. Once a duplicate
key has been overwritten, serializing the object again cannot bring it back.

1. Write down what your application should accept for each reply. Record the
   decision and value from your current parser and validator.
2. Give the same text to LLMSerde with [your existing Pydantic or Zod validator](getting-started.html#use-your-existing-runtime-validator)
   or [your Rust type](#run-the-triage-example). Keep the same schema and
   application checks. Leave tool execution out of the comparison.
3. Compare the decisions **and** the values. Review new acceptances as carefully
   as new rejections. A trailing comma can pass the default parser even when
   your current JSON decoder refuses it. [Choose which changes to allow](#decide-what-your-application-permits).

For a larger sample, [batch the saved replies](index.html#from-model-reply-to-application-code)
to inspect parser decisions. The CLI has no access to your application validator.
Keep a disagreement as a regression test before changing the production path.

Found a surprising result? Keep the input, parser version, configuration,
type/decoder and expected decision together. The report alone does not contain
the raw text. [Make a small reproducible case →](examples.html#reproduce-or-challenge-the-result)
Remove credentials and personal data before sharing; confirm that the sanitized
case still reproduces the result. Rechecking it needs no new model request.

## When you do not need it

If duplicate keys are your only concern, a Python `object_pairs_hook` that
rejects repeated names may be enough. If your input is always one
valid JSON value, your standard parser and a validator may be enough. If your
SDK hands you a validated object of your own type and you never hold undecoded
text, you may not need another parser. LLMSerde earns its place when text can
arrive in prose or fences, when normalization must be visible, when ambiguity
and recovery need an explicit policy, or when several integrations interpret
responses: separate interpretations can accumulate inconsistent policies, and
one explicit rule can reduce repeated integration work. It never certifies
truth, intent, provider completion or permission to act.

### Compare responsibilities

The external-tool rows summarize primary documentation checked on 14 October
2026, not a pinned-version, executed comparison on shared inputs. LLMSerde's
own behavior is exercised by the [triage example above](#run-the-triage-example);
that does not establish another tool's result on the same reply.

<dl class="ownership-list">
<div><dt>Anthropic Python SDK</dt><dd><a href="https://platform.claude.com/docs/en/build-with-claude/structured-outputs"><code>messages.parse</code></a> prepares the provider-facing schema and validates the result against the original constraints; <code>transform_schema</code> is also independently available. It may be all you need when its validated object and existing diagnostics meet your application's needs.</dd></div>
<div><dt>BAML</dt><dd>The <a href="https://docs.boundaryml.com/guide/baml-advanced/modular-api">modular <code>b.parse</code> API</a> parses responses obtained through other SDKs; <a href="https://docs.boundaryml.com/guide/baml-advanced/checks-and-asserts">checks and asserts</a> validate parsed values. It may be all you need when your types and validations already live in BAML.</dd></div>
<div><dt>json_repair</dt><dd><a href="https://github.com/mangiucugna/json_repair">Repairs malformed JSON</a>, with a strictness option, repair logging and schema-guided standard and salvage modes. It may be all you need when you want repaired JSON and its log is the record you need.</dd></div>
<div><dt>LLMSerde</dt><dd>The <a href="#decide-what-your-application-permits">parser</a> selects one candidate or refuses ambiguity, checks duplicate keys and unsafe integers before your type, and reports operations, spans and unrun checks. Consider it when you hold text and want that recorded decision in Rust, Python or Node, with your validator beside it.</dd></div>
</dl>

Overlap is expected, and this is not a ranking. You can parse text with
LLMSerde and keep validating with the tools you already use.

Next: [put the boundary inside a host or pipeline →](ecosystem.html) · [read the worked MCP example →](valid-json-is-not-an-accepted-action.html)
