# Inspect a parsing decision

<p class="eyebrow">01 / Application authors · The acceptance notebook, five scenarios</p>

See how model text becomes a parsed JSON value or a rejection. Compare each
input and policy with the result. For objects used by application code,
[start with your language](getting-started.html).

Accepted means the recorded parsing checks passed. Recovery has a distinct
`recovered` disposition; rejection has no value. Your application can still
refuse recovery or require schema and business-rule checks.

These are **reference fixtures / expected reports** from the same pinned core
as the RFCs, not executions in your browser or during the website build.

<!-- FIXTURE_EXPLORER -->

## Parse JSON inside a Markdown code fence

Try a variation of the [support ticket example](use.html#run-the-triage-example).
Suppose the model wraps the same reply in a Markdown code block.

~~~~text
```json
{"kind":"bug","urgent":true,}
```
~~~~

With the default Rust parser in 0.1.0, the report records `extract_candidate`
for the object inside the fence and `syntax_normalization` for the trailing
comma. Remove that comma and run it again. The same
`Triage { kind: Bug, urgent: true }` comes back, but the report now records
only extraction. Neither input needs truncation repair or nested salvage.

## Reproduce or challenge the result

**Have a reply that broke your application? Make it a small, repeatable case.**
Start with [the runnable object-and-rejection trial](use.html#one-object-one-report),
then replace its illustrative text with a non-sensitive input of your own.

The two truncation cases use exactly the same input; only the explicit repair
control differs. Repair cannot establish that the model finished its answer.
Normalization records a changed stage, not a detailed edit trace.

To investigate a real reply, retain its original text deliberately, along with
the parser revision, configuration and decoder identity. The report does not
contain the raw payload. With those inputs you can repeat the parsing check
without another model request; schema checks also need their original schema
and identified validator. Avoid putting private payloads into routine logs.

For another engineer to check it, include the expected decision, the actual
report, exact input, parser version, policy and type/decoder, plus a command that
reproduces the result. Remove credentials and personal data before sharing, and
rerun the sanitized case. Sharing a report alone does not supply the missing
input or prove that its checks ran.

[Run the envelope comparison](../docs/REPRODUCE.md#replay-the-acceptance-contract-envelopes)
against the independently specified expectations. Do not regenerate expectations
to match an implementation failure. Read [the acceptance contract](../docs/rfcs/0004-acceptance-report.md)
for each field's meaning. The parser fixtures, provider transcripts and
MCP-boundary cases answer different questions; their [evidence is reported separately](evidence.html).

Ready to integrate? [Choose Rust, Python or TypeScript](use.html#choose-your-language),
or follow [the MCP host recipe from proposed arguments to dispatch](valid-json-is-not-an-accepted-action.html).
