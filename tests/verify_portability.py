"""Execute the exact provider-contract example against pinned local sources.

Opt-in, offline verification; never a website build input. Cargo dependencies
must be cached. Records and isolated source/consumer trees stay under /tmp.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from verify_triage import ROOT, SOURCE_SHAS, block, git, identified


def example():
    source = (ROOT / 'source/provider-contract.md').read_text()
    excerpt, program = re.findall(r'```rust\n(.*?)\n```', source, re.S)
    assert all(line in program for line in excerpt.splitlines())
    return program, block('provider-contract.md', 'toml') + '\n'


CONTROLS = r'''
    fn decode<P: FromProviderResponse>(native: Value) -> Result<ChatResponse, Error> {
        Ok(P::from_provider_response(serde_json::from_value(native)?)?)
    }
    type Make = fn(&str) -> Value;
    type Decode = fn(Value) -> Result<ChatResponse, Error>;
    let adapters: [(&str, Make, Decode); 5] = [
        ("OpenAI Chat", chat_reply, decode::<OpenAi>),
        ("Anthropic", anthropic_reply, decode::<Anthropic>),
        ("Mistral", chat_reply, decode::<Mistral>),
        ("Ollama native", ollama_reply, decode::<OllamaChat>),
        ("vLLM", vllm_reply, decode::<Vllm>),
    ];
    let mut stricter = original.clone();
    stricter["properties"]["urgent"]["const"] = json!(false);
    let stricter_validator = jsonschema::options()
        .with_draft(jsonschema::Draft::Draft202012).build(&stricter)?;
    let reference = from_llm_with_report::<Triage>(reply, Default::default())?;
    for (name, make, decode) in adapters {
        let response = decode(make(reply))?;
        let accepted = accept_triage(&response, &validator)?;
        assert_eq!(accepted.value, Triage { kind: IssueKind::Bug, urgent: true });
        assert_eq!(serde_json::to_value(&accepted.report)?, serde_json::to_value(&reference.report)?);
        assert_eq!(accepted.report.checks["schema"], "not_run");
        assert_eq!(accepted.report.provider["status"], "unavailable");
        assert_eq!(accepted.report.preservation["status"], "unknown");

        // The validator is really used, not merely constructed next to the parser.
        assert_eq!(accept_triage(&response, &stricter_validator).unwrap_err().to_string(),
            "original schema rejected the application object");
        let not_urgent = decode(make(r#"{"kind":"bug","urgent":false}"#))?;
        assert!(!accept_triage(&not_urgent, &stricter_validator)?.value.urgent);

        // The rule rejects an object that both the schema and Rust type allow.
        let wrong_rule = decode(make(r#"{"kind":"feature","urgent":true}"#))?;
        assert_eq!(accept_triage(&wrong_rule, &validator).unwrap_err().to_string(),
            "application rule: only a bug may be urgent");
        let allowed_feature = decode(make(r#"{"kind":"feature","urgent":false}"#))?;
        assert_eq!(accept_triage(&allowed_feature, &validator)?.value.kind, IssueKind::Feature);

        for (raw, stage) in [
            (r#"{"kind":"bug","urgent":"yes"}"#, "deserialization"),
            (r#"{"kind":"unknown","urgent":true}"#, "deserialization"),
            (r#"{"kind":"bug"}"#, "deserialization"),
            (r#"{"kind":"bug","urgent":true,"extra":1}"#, "deserialization"),
            (r#"{"kind":"bug","urgent":true,"urgent":false}"#, "value_policy"),
            (r#"{"kind":"bug","urgent":true} {"kind":"question","urgent":false}"#, "selection"),
        ] {
            let bad = decode(make(raw))?;
            let error = accept_triage(&bad, &validator).unwrap_err();
            let rejection = error.downcast_ref::<Box<llmserde_typed::ParseRejection>>()
                .map(Box::as_ref).expect("the parser's rejection is retained");
            assert_eq!(rejection.error["stage"], stage, "{name}: {raw}");
        }
        let normalized = decode(make("Suggested triage:\n{\"kind\":\"bug\",\"urgent\":true,}"))?;
        let normalized = accept_triage(&normalized, &validator)?;
        assert_eq!(normalized.value, accepted.value);
        assert_eq!(normalized.report.transformations["operations"][0]["code"], "extract_candidate");
        assert_eq!(normalized.report.transformations["operations"][1]["code"], "syntax_normalization");
        assert_eq!(normalized.report.disposition, "accepted");
        assert_eq!(normalized.report.outcome["was_repaired"], false);

        // Finish reasons differ on the wire; they still reach the same guard.
        let mut incomplete = make(reply);
        match name {
            "Anthropic" => incomplete["stop_reason"] = json!("max_tokens"),
            "Ollama native" => {
                incomplete["done"] = json!(false);
                incomplete["done_reason"] = Value::Null;
            },
            _ => incomplete["choices"][0]["finish_reason"] = json!("length"),
        }
        assert_eq!(accept_triage(&decode(incomplete)?, &validator).unwrap_err().to_string(),
            "not a completed text answer for this trial");
        for reason in [None, Some(FinishReason::ContentFilter), Some(FinishReason::Other("new-status".into()))] {
            let mut stopped = response.clone();
            stopped.choices[0].finish_reason = reason;
            assert!(accept_triage(&stopped, &validator).is_err());
        }
        let mut multiple = response.clone();
        multiple.choices.push(response.choices[0].clone());
        assert_eq!(accept_triage(&multiple, &validator).unwrap_err().to_string(), "expected one choice");
        multiple.choices.clear();
        assert!(accept_triage(&multiple, &validator).is_err());
        let mut refusal = response.clone();
        refusal.choices[0].message.extra.insert("refusal".into(), json!("declined"));
        assert!(accept_triage(&refusal, &validator).is_err());
        println!("PASS: {name} same report, schema/rule controls, type/ambiguity/duplicate rejection, normalization, completion/choice/refusal guards");
    }

    // Reasoning is decoded separately and is not parsed as the answer.
    let mut reasoning = vllm_reply(reply);
    reasoning["choices"][0]["message"]["reasoning"] = json!(r#"{"kind":"question","urgent":false}"#);
    let decoded = decode::<Vllm>(reasoning.clone())?;
    assert_eq!(decoded.choices[0].message.reasoning_content.as_deref(),
        Some(r#"{"kind":"question","urgent":false}"#));
    assert_eq!(decoded.choices[0].message.extra["reasoning"],
        reasoning["choices"][0]["message"]["reasoning"]);
    assert_eq!(accept_triage(&decoded, &validator)?.value.kind, IssueKind::Bug);
    reasoning["choices"][0]["message"]["reasoning_content"] = json!("conflict");
    assert!(decode::<Vllm>(reasoning).is_err());

    // Unsupported intent is an error, not proof that every request is portable.
    use llmserde_providers::{convert::ConvertError, types::ResponseFormat};
    let mut unsupported = request.clone();
    unsupported.response_format = Some(ResponseFormat::JsonObject);
    assert!(matches!(Anthropic::into_provider_request(&unsupported),
        Err(ConvertError::UnsupportedFeature { .. })));
    unsupported.response_format = None;
    unsupported.tools = serde_json::from_value(json!([{
        "type":"function", "function":{
            "name":"triage", "parameters":original.clone(), "strict":true
        }
    }]))?;
    assert!(matches!(OllamaChat::into_provider_request(&unsupported),
        Err(ConvertError::UnsupportedFeature { .. })));
    unsupported.tools[0].function.strict = false;
    assert!(OllamaChat::into_provider_request(&unsupported).is_ok());
    // Document the guard's limit too: the codec maps done_reason, not a full
    // native lifecycle validation. Contradictory native flags need a native check.
    let mut contradictory = ollama_reply(reply);
    contradictory["done"] = json!(false);
    let converted = decode::<OllamaChat>(contradictory)?;
    assert_eq!(converted.choices[0].finish_reason, Some(FinishReason::Stop));
    assert!(accept_triage(&converted, &validator).is_ok());
    assert_eq!(serde_json::to_value(&request)?, before);
    assert!(original["properties"]["urgent"].get("const").is_none());
    println!("PASS: separate vLLM reasoning, alias conflict, unsupported Anthropic/Ollama requests, native lifecycle limit, original inputs unchanged");
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, default=ROOT.parent)
    args = parser.parse_args()
    sources = args.sources.resolve()
    setup = (ROOT / 'source/use.md').read_text()
    for name, sha in SOURCE_SHAS.items():
        identified(sources / name, sha)
        assert f'git -C {name} checkout --detach {sha}' in setup
    program, manifest = example()
    out = Path(tempfile.mkdtemp(prefix='llmserde-portability-check-'))
    for name, sha in SOURCE_SHAS.items():
        subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', '--no-checkout',
                        str(sources / name), str(out / name)], check=True)
        git(out / name, 'checkout', '--quiet', '--detach', sha)
    consumer = out / 'provider-contract-demo'
    (consumer / 'src').mkdir(parents=True)
    (consumer / 'Cargo.toml').write_text(manifest)
    (consumer / 'src/main.rs').write_text(program + '\n')
    env = dict(os.environ, CARGO_TARGET_DIR=str(out / 'target'))
    records = []

    def run(command):
        result = subprocess.run(command, cwd=consumer, env=env, text=True, capture_output=True)
        records.append({'command': command, 'stdout': result.stdout, 'stderr': result.stderr,
                        'returncode': result.returncode})
        print(result.stdout, end='')
        if result.returncode:
            print(result.stderr, end='')
            result.check_returncode()
        return result.stdout

    run(['rustc', '--version'])
    run(['cargo', '--version'])
    run(['cargo', 'generate-lockfile', '--offline'])
    run(['cargo', 'fetch', '--locked', '--offline'])
    graph = run(['cargo', 'tree', '--locked', '--offline', '--edges', 'normal', '--prefix', 'none'])
    for forbidden in ('llmserde-client', 'reqwest', 'rustls', 'tokio'):
        assert forbidden not in graph, forbidden
    output = run(['cargo', 'run', '--locked', '--offline'])
    assert output == block('provider-contract.md', 'text') + '\n'
    # Execute the complete documented program first, then add test-only controls
    # in main's scope. No hidden helper is needed by the public example.
    prefix, suffix = program.rsplit('    Ok(())', 1)
    assert suffix.strip() == '}'
    (consumer / 'src/main.rs').write_text(prefix + CONTROLS + '\n    Ok(())' + suffix + '\n')
    checked = run(['cargo', 'run', '--locked', '--offline'])
    assert checked.count('PASS:') == 6
    for name, sha in SOURCE_SHAS.items():
        identified(sources / name, sha)
    report = {
        'site_source': git(ROOT, 'rev-parse', 'HEAD'),
        'site_dirty': bool(git(ROOT, 'status', '--porcelain')),
        'isolated_source_clones': SOURCE_SHAS,
        'page_sha256': hashlib.sha256((ROOT / 'source/provider-contract.md').read_bytes()).hexdigest(),
        'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'cargo_lock_sha256': hashlib.sha256((consumer / 'Cargo.lock').read_bytes()).hexdigest(),
        'commands': records,
        'scope': 'Synthetic non-streaming codec and application checks from local Git clones; cached dependencies; no model call, client, HTTP, live deployment or registry install.',
    }
    (out / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Verification artifacts: {out}')


if __name__ == '__main__':
    main()
