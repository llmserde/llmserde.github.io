# Shared libraries. Independent applications.

<p class="eyebrow">Project</p>

LLMSerde is building a common layer for applications that use LLMs: parsing,
schema tools, provider conversion and optional transport, with language bindings,
a CLI and test cases other implementations can reuse. These are separate
components, not a framework that takes over the application.

The immediate result can be small: a model reply becomes your application's
object. The wider purpose is that each SDK, host and agent builder should not
have to rediscover the same wire-format behavior or invent an incompatible way
to explain a parsing decision. Share those mechanics; keep application policy
above them. [Find the component for your job →](ecosystem.html#repository-responsibilities)

## The model proposes. The application decides.

You may get a response through a provider SDK today and a local model tomorrow.
Keep your target type, parsing configuration and original schema checked by your
chosen validator. For supported Chat paths, the Rust provider codecs can also
translate requests and replies into shared types; the optional client handles
transport. [One offline trial checks the same contract through five adapters](provider-contract.html).
This is portability of application checks, not equivalence of models, features
or provider lifecycle. Standalone parsing still works with text from your own SDK.

A report makes selection, normalization and explicit recovery inspectable. With
captured input and identified configuration, a developer can reproduce a check
without asking a model again. This helps separate a model's supplied text from
the processing around it, while leaving unmeasured conversion effects marked
unknown. The [MCP host recipe](valid-json-is-not-an-accepted-action.html) makes
this concrete: one Rust `ForecastArgs` type at both ends, the original tool
schema retained, and a record of the checks before dispatch. It is an offline
Rust demonstration; the wider MCP integration remains a proposal.

## A boundary more languages can share

Rust deserializes into the caller's type. Python and Node compose their own
runtime decoders over the shared core. The next ambition is that developers in
other languages can do the same in process; [the C ABI is a proposal](ecosystem.html#more-languages-the-same-boundary),
with no shipped artifact yet. Each runtime keeps its own type semantics.

The [versioned acceptance contract](rfcs/0004-acceptance-report.html) is also
available as a design for independent implementations. Shared reference cases
give two parsers a way to expose and investigate a disagreement. A common
record is useful without claiming a standard, certification or identical
behavior in every language.

The provider corpus is another independent entry point: plain-JSON inputs,
expectations derived from named source contracts, and reports with explicit
scope. An SDK can use those cases without adopting the Rust types or calling
an LLMSerde service. Cases are authored in `llmserde-providers` and exported to
`llmserde-conformance`; the [reproduction guide](reproduce.html) identifies the
snapshot being checked. Shared fixtures are useful even when implementations
make different architectural choices.

## Before you depend on it

- Rust libraries 0.1.0 are on crates.io. [Try the Rust example](use.html#run-the-triage-example)
  or browse the [public source repositories](ecosystem.html#repository-responsibilities).
  [Install LLMSerde 0.1.0 for Python from PyPI](install.html#python) or
  [build the Node.js addon from source](getting-started.html#typescript-infer-from-runtime-validation).
  [Check release status](launch.html).
- One maintainer looks after the project. [Governance](../GOVERNANCE.md)
  describes ownership. The project claims no independent adoption or endorsement.
- During 0.x, minor releases may include breaking changes with migration notes.
  See the [compatibility and deprecation policy](../COMPATIBILITY_POLICY.md)
  for exceptions covering vendor changes and security fixes.
- Use the [contact page](contact.html) for general questions or confidential
  vulnerability reports. No response-time commitment applies to general questions.

## Contribute to the component that owns the behavior

Start with a small input your application needs to handle. Compare it with
[the parsing examples](examples.html), or replay the provider corpus against
your own implementation without building Rust. The
[repository responsibilities](ecosystem.html#repository-responsibilities) identify
where each behavior belongs. A useful report
includes the component and version, a small input, the observed value or
rejection, the expected behavior and the reason for that expectation. Remove
credentials and confidential application data from examples.

For provider cases, distinguish the protocol from the implementation serving it.
Record provenance and whether a payload is a copied example, a synthetic case
derived from a contract or a redacted live capture. Add cases to the canonical
corpus in providers; the conformance repository is generated from it.

The [contributor setup guide](contributing.html) describes local development.
Open an issue or submit a pull request in the repository that owns the
behavior. Send vulnerability reports privately through the [security contact](contact.html#reporting-a-suspected-vulnerability).

## RFCs explain decisions

The [RFC series](rfcs/index.html) explains decisions behind the APIs:
[0004](rfcs/0004-acceptance-report.html) defines the parsing report,
[0005](rfcs/0005-mcp-acceptance-boundary.html) proposes the wider MCP integration
around the implemented Rust recipe, and
[0006](rfcs/0006-typed-admission-across-languages.html) proposes the C ABI.
Read each document's status and implementation evidence. Future-dated decision
records are flagged in the notebook; a planned date is not a historical event.

Ordinary changes use pull-request review. Changes to public APIs, approximation
policy or provider contracts should explain the compatibility impact and carry
discriminating tests.

## Ownership, licences and recovery

[Governance](../GOVERNANCE.md) records maintainer responsibilities and how
maintainership can expand. [Maintenance procedures](../MAINTAINING.md) describe
release and recovery work. Those documents make ownership inspectable; they do
not establish that every operational launch gate has already passed.

Project code uses MIT OR Apache-2.0. Third-party examples and native dependencies
retain their own attribution and notices; project licensing does not relicense
that material. These licences permit independent use and forks, including
commercial use subject to their terms. They do not prohibit proprietary
derivatives.

[Contact and security routes](contact.html) · [Current release status](launch.html)
