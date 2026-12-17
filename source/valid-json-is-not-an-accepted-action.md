# Valid JSON is not an accepted action

<p class="eyebrow">02 / Hosts and integrators · Worked example</p>

<p class="lede">The model proposes. Your application owns its contract.</p>

An MCP host receives model-proposed arguments as text. The forecast tool needs
a `ForecastArgs` struct with a location and a number of days. LLMSerde handles
the parsing step; the host keeps its own schema checks and dispatch decision.

The [Rust MCP host recipe](https://github.com/llmserde/llmserde-client/tree/c5b00c87c68e8a8894e389179ac2deb3734008d7/recipes/mcp-host)
shows the whole path. In its accepted fixture, streamed text becomes:

```json
{"location":"Boston, MA","days":3}
```

The host parses the arguments, checks its original schema, deserializes a
`ForecastArgs`, and revalidates the serialized value it will send. That value
reaches `tools/call` once; the tool returns a fixed offline forecast. The
application now has useful data and a record of how it was admitted.

The tool's original schema is derived from the same Rust type used by the host
and server. It declares a nonempty location, one to fourteen days and no unknown
fields. The host retains it even when preparing a separate schema projection
for the model. This is a synthetic, in-process SDK exchange, with no model or
external tool request.

The recipe uses `rmcp 3.13.0` with protocol revision `2026-07-28`. It demonstrates
one Rust host integration; there is no shipped LLMSerde MCP adapter or claim of
general MCP conformance.

## One value, several questions

The useful boundary connects application-owned decisions without pretending
they are one automatic validator:

| Stage | Who performs it | What it answers |
|---|---|---|
| Parsing and evidence | LLMSerde under the selected parsing policy | Which text became a value, and what normalization or recovery occurred? |
| Original-schema validation | The host's chosen validator | Does that parsed value satisfy the original tool contract? |
| Typed conversion | Serde in this Rust recipe | Can the value become the application's `ForecastArgs`? |
| Dispatch-value revalidation | The host's chosen validator | Does the serialized typed value still satisfy the original schema? |
| Acceptance and dispatch | The host | Did the required completion, parsing, schema and binding checks pass? |

The parser report remains intact beside the host's records. Its `schema: not_run`
does not change when the host performs validation. Permissions and other
application rules still belong to the application.

For ordinary model text, the [Rust quickstart](getting-started.html#rust-deserialize-and-inspect)
can deserialize directly into your type. Python and Node compose synchronous
runtime decoders; their native type checks are not identical to Rust's. The
recipe deliberately parses a generic value first so schema validation runs
before a decoder can drop a field, insert a default or coerce a type.

## When a typed value is not enough

Now change the proposal:

```json
{"location":"Boston","days":30}
```

The JSON is valid. A Rust `u8` holds thirty. Deserialization can succeed. The
contract still says no.

An ordinary schema validator can reject this value. LLMSerde's contribution is
getting text into a usable value under an explicit parsing policy, with the
report the application can inspect alongside its validation result.

## Replay the decision, not the action

The [pinned recipe](https://github.com/llmserde/llmserde-client/tree/c5b00c87c68e8a8894e389179ac2deb3734008d7/recipes/mcp-host)
contains this thirty-day proposal as a synthetic streaming fixture. Its test checks
that the original-schema validator refuses `/days` and that **zero tool calls
are dispatched**. Parsing acceptance and schema refusal are separate records.

From that client source checkout, with its pinned sibling dependencies prepared
and Cargo dependencies already fetched, replay just this case:

```bash
cargo test --locked --offline --manifest-path recipes/mcp-host/Cargo.toml --test cases case_4_is_still_refused_at_step_7_against_the_original_schema -- --exact
```

This runs an in-process test, not a model request or a call to an external tool.
It checks the fixture against explicit assertions; this page itself executes
nothing. For setup and the complete suite, follow the recipe README.

In your application, retain the actual raw argument text, relevant completion
evidence, original schema, and identified parser, policy, decoder and validator
configuration. Run those checks **before** dispatch. You can re-evaluate the
captured output without asking the model again. LLMSerde does not
automatically intercept calls, sandbox tools, authorize operations, undo effects
or reproduce a live model's next response. Do not reconstruct supposed raw
evidence by re-serializing an already-decoded value.

## The same evidence can support different policies

Suppose the raw proposed arguments are:

```text
Here are the arguments: {"location":"Paris","days":2,}
```

The general-purpose parser extracts the object and normalizes the trailing
comma. Its report records both operations. An application may permit that for
model prose and refuse it when it requires native argument text to be strict JSON.

The recipe makes the choice explicit. Its `NativeStrict` profile refuses the prose prefix
and the syntax normalization. A separately selected `TextAdmission` profile
admits both, then runs the remaining checks. Both decisions are made from the
same, unchanged parser evidence. The tests assert the paired decisions rather
than rewriting the upstream report to justify either one.

Legal JSON whitespace is not prose. A newline before and after an otherwise
valid object is permitted by the JSON grammar and is admitted by `NativeStrict`,
which inspects the actual prefix and suffix bytes rather than assuming that any
selected span shorter than the input is suspect.

> Evidence describes what happened. Policy decides what to permit. Neither
> should silently rewrite the other.

## Complete JSON is not completed generation

A stream can carry a complete argument object without carrying the successful
terminal state the host requires. The recipe tests identical argument fragments
with different completion evidence. Removing the terminal check changes its
dispatch decision. This isolates the completion check from syntax; it does not
measure how often a provider fails.

## Preserve the original schema

You own this contract: author the JSON Schema yourself or generate it from
your application types. You choose the validator, dialect and application rules;
the model's preferred schema representation does not replace them.

A generation-facing schema can differ from the application schema. Keep the
original contract for local validation rather than assuming a projection has
identical constraints.

llmserde's projection report exposes the structural changes made by its own
normalizer, per JSON pointer, without generating a grammar. It does not claim to
reveal any provider's internal enforcement. The application keeps the original
schema and validates the actual value against it.

In the recipe, `days: 30` reaches the original-schema check and is refused. A
negative control disables that check and shows that deserialization alone would
not enforce the maximum. When the original-schema check passes, the host
deserializes, then reserializes and revalidates the typed value. The value being
sent must satisfy the contract, not merely an earlier representation of it.
The exact scope is in the
[schema guarantees](../docs/SCHEMA-GUARANTEES.md).

## A tool error is a result, not an absence

After a request is sent, another set of distinctions has to survive. A tool may
need more input. It may return a completed result flagged as an error. That
error content may help the model correct its next proposal without ever
becoming successful application data.

The [boundary suite](https://github.com/llmserde/llmserde-providers/tree/a37bddbb9c24efdf77be5d6f1adc5d1c492e977f/conformance/boundary)
records admission, dispatch, interaction, result availability and outcome as
separate decisions. Its tool-error case is available and unsuccessful. Its
input-required case is a sent request awaiting input, not a refused dispatch.
Nine replayable cases, plain JSON, authored policy decisions rather than claims
about live provider reliability or MCP conformance.

The recipe and the suite are different artifacts and are never presented as one
experiment.

## Bring this boundary into your application

The [language quickstarts](getting-started.html) use the same forecast arguments
to build objects in Rust, Python and TypeScript. They demonstrate parsing and
type conversion; this recipe adds original-schema validation, completion and
dispatch checks. The standalone parser also works on ordinary model responses,
with no MCP dependency.

The report helps distinguish what the model supplied from the parser's recorded
selection and transformations. It does not measure every decoder effect:
preservation remains unknown. Reproducible checks do not certify factual truth,
authenticate reports, prove honest execution or grant permission to act.
Retain private captured inputs deliberately, outside ordinary logs.

The [acceptance contract](../docs/rfcs/0004-acceptance-report.md) defines the record;
[reproduction instructions](reproduce.html) identify the commands and their
scope. These source-backed demonstrations run offline and make no claim about
live-provider reliability.

[Start with your language →](getting-started.html) · [Reproduce the evidence →](reproduce.html) · [Read the acceptance contract →](../docs/rfcs/0004-acceptance-report.md)
