"""Execute the site's Rust showcase from identified local sources, offline.

This is an opt-in verification tool, never a website build input. Dependencies
must already be cached. Generated Cargo consumers and results stay in /tmp.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CORE_SHA = '46c2d8de99c0f3764519215c37d1ddd41b83ac1a'
TYPED_SHA = '3ba99f641fcb48fde2f007c0ddb0986c78515009'
SOURCE_SHAS = {
    'llmserde': CORE_SHA,
    'llmserde-typed': TYPED_SHA,
    'llmserde-providers': '9a772fe13f0c9cf45cf25f31441b646fd666964d',
    'llmserde-jsonschema': '5414f2de7d52ad9ee764d1b76f7cbecde501a4c4',
}


def block(page, language):
    return re.search(r'```' + language + r'\n(.*?)\n```',
                     (ROOT / 'source' / page).read_text(), re.S)[1]


def raw_reply(code):
    return re.search(r'let reply = r#"(.*?)"#;', code, re.S)[1]


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def identified(root, sha):
    assert git(root, 'rev-parse', 'HEAD') == sha, f'{root}: different source revision'
    assert not git(root, 'status', '--porcelain'), f'{root}: source checkout is dirty'


CONTROLS = r'''
    let clean = r#"{"kind":"bug","urgent":true}"#;
    let parsed = llmserde_typed::from_llm_with_report::<Triage>(clean, Default::default())?;
    assert!(matches!(parsed.value.kind, IssueKind::Bug) && parsed.value.urgent);
    assert_eq!(parsed.report.contract_version, "acceptance-report/0.1");
    assert_eq!(parsed.report.transformations["operations"].as_array().unwrap().len(), 0);
    assert_eq!(parsed.report.checks["original_syntax"], "passed");
    assert!(serde_json::from_str::<Triage>(clean).is_ok());
    assert!(serde_json::from_str::<Triage>(reply).is_err());

    let normalized = llmserde_typed::from_llm_with_report::<Triage>(reply, Default::default())?;
    assert_eq!(format!("{:?}", normalized.value), "Triage { kind: Bug, urgent: true }");
    assert!(matches!(normalized.value.kind, IssueKind::Bug) && normalized.value.urgent);
    assert_eq!(normalized.report.disposition, "accepted");
    assert_eq!(normalized.report.checks["original_syntax"], "failed");
    assert_eq!(normalized.report.checks["effective_syntax"], "passed");
    assert_eq!(normalized.report.checks["deserialization"], "passed");
    assert_eq!(normalized.report.checks["schema"], "not_run");
    assert_eq!(normalized.report.checks["application_rules"], "not_run");
    assert_eq!(normalized.report.outcome["was_repaired"], false);
    assert_eq!(normalized.report.outcome["was_salvaged"], false);
    assert_eq!(normalized.report.preservation["status"], "unknown");
    let operations = normalized.report.transformations["operations"].as_array().unwrap();
    assert_eq!(operations.len(), 2);
    assert_eq!(operations[0]["code"], "extract_candidate");
    assert_eq!(operations[1]["code"], "syntax_normalization");
    for (json, count) in [(clean, 1), (r#"{"kind":"bug","urgent":true,}"#, 2)] {
        let fenced = format!("```json\n{json}\n```");
        let result = llmserde_typed::from_llm_with_report::<Triage>(&fenced, Default::default())?;
        assert!(matches!(result.value.kind, IssueKind::Bug) && result.value.urgent);
        let steps = result.report.transformations["operations"].as_array().unwrap();
        assert_eq!(steps.len(), count);
        for i in 0..count {
            assert_eq!(steps[i]["code"], operations[i]["code"]);
        }
        assert_eq!(result.report.outcome["was_repaired"], false);
        assert_eq!(result.report.outcome["was_salvaged"], false);
    }
    for operation in operations {
        let span = operation["input_span"].as_array().unwrap();
        let start = span[0].as_u64().unwrap() as usize;
        let end = span[1].as_u64().unwrap() as usize;
        assert_eq!(&reply[start..end], r#"{"kind":"bug","urgent":true,}"#);
    }
    let repeated = llmserde_typed::from_llm_with_report::<Triage>(reply, Default::default())?;
    assert_eq!(serde_json::to_value(&normalized.report)?, serde_json::to_value(&repeated.report)?);

    for input in [
        r#"{"kind":"bug","urgent":"yes"}"#,
        r#"{"kind":"unknown","urgent":true}"#,
        r#"{"kind":"bug"}"#,
        r#"{"kind":"bug","urgent":true,"extra":1}"#,
    ] {
        let refusal = llmserde_typed::from_llm_with_report::<Triage>(input, Default::default()).unwrap_err();
        assert_eq!(refusal.error["stage"], "deserialization");
        assert_eq!(refusal.report.checks["deserialization"], "failed");
    }
    let duplicate = llmserde_typed::from_llm_with_report::<Triage>(
        r#"{"kind":"bug","urgent":true,"urgent":false}"#, Default::default()).unwrap_err();
    assert_eq!(duplicate.error["stage"], "value_policy");
    assert_eq!(duplicate.report.checks["deserialization"], "not_run");
    let ambiguous = llmserde_typed::from_llm_with_report::<Triage>(
        r#"{"kind":"bug","urgent":true} {"kind":"question","urgent":false}"#,
        Default::default()).unwrap_err();
    assert_eq!(ambiguous.error["code"], "ambiguous_candidates");
    assert_eq!(ambiguous.error["stage"], "selection");
    assert_eq!(ambiguous.report.checks["deserialization"], "not_run");
    println!("PASS: clean, normalized, wrong boolean, enum, missing field, extra field, duplicate, ambiguity, repeat check, strict-parser control");
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, default=ROOT.parent)
    args = parser.parse_args()
    sources = args.sources.resolve()
    use_source = (ROOT / 'source/use.md').read_text()
    for name, sha in SOURCE_SHAS.items():
        identified(sources / name, sha)
        assert f'git -C {name} checkout --detach {sha}' in use_source
    homepage, program = block('index.md', 'rust'), block('use.md', 'rust')
    assert raw_reply(homepage) == raw_reply(program)
    assert all(line.strip() in [s.strip() for s in program.splitlines()]
               for line in homepage.splitlines())

    out = Path(tempfile.mkdtemp(prefix='llmserde-triage-check-'))
    # Isolated clones expose missing sibling manifests rather than following
    # symlinks back into a fully provisioned developer workspace. The remote
    # acquisition step is substituted by local Git transport, not claimed as
    # anonymous GitHub access or public availability.
    for name, sha in SOURCE_SHAS.items():
        subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', '--no-checkout',
                        str(sources / name), str(out / name)], check=True)
        git(out / name, 'checkout', '--quiet', '--detach', sha)
    consumer = out / 'triage-demo'
    (consumer / 'src/bin').mkdir(parents=True)
    manifest = block('use.md', 'toml') + '\n'
    (consumer / 'Cargo.toml').write_text(manifest)
    (consumer / 'src/main.rs').write_text(program + '\n')
    wrapper = 'fn main() -> Result<(), Box<dyn std::error::Error>> {\n'
    env = dict(os.environ, CARGO_TARGET_DIR=str(out / 'target'))
    records = []

    def run(command):
        result = subprocess.run(command, cwd=consumer, env=env, text=True, capture_output=True, check=True)
        records.append({'command': command, 'stdout': result.stdout, 'stderr': result.stderr})
        print(result.stdout, end='')
        return result.stdout

    run(['cargo', 'generate-lockfile', '--offline'])
    run(['cargo', 'fetch', '--locked', '--offline'])
    graph = run(['cargo', 'tree', '--locked', '--offline', '--edges', 'normal', '--prefix', 'none'])
    assert 'llmserde-providers' not in graph and 'llmserde-jsonschema' not in graph
    output = run(['cargo', 'run', '--locked', '--offline'])
    assert output.startswith('Triage: Bug, urgent=true\nNeeds review: true\n')
    assert 'extract_candidate' in output and 'syntax_normalization' in output
    assert 'Wrong boolean: rejected at deserialization\n' in output
    assert 'Two objects: ambiguous_candidates, deserialization not_run\n' in output
    app_lock = hashlib.sha256((consumer / 'Cargo.lock').read_bytes()).hexdigest()
    # Additional test consumers are separate from the exact documented setup.
    (consumer / 'Cargo.toml').write_text(manifest + 'serde_json = "1"\n')
    (consumer / 'src/bin/homepage.rs').write_text(wrapper + homepage + '\nOk(())\n}\n')
    (consumer / 'src/bin/controls.rs').write_text(wrapper + homepage + CONTROLS + '\nOk(())\n}\n')
    run(['cargo', 'generate-lockfile', '--offline'])
    for name in ('homepage', 'controls'):
        run(['cargo', 'run', '--locked', '--offline', '--quiet', '--bin', name])
    for name, sha in SOURCE_SHAS.items():
        identified(sources / name, sha)
    report = {'core_sha': CORE_SHA, 'typed_sha': TYPED_SHA, 'site_source': git(ROOT, 'rev-parse', 'HEAD'),
              'site_dirty': bool(git(ROOT, 'status', '--porcelain')), 'commands': records,
              'isolated_source_clones': SOURCE_SHAS,
              'documented_cargo_lock_sha256': app_lock,
              'control_cargo_lock_sha256': hashlib.sha256((consumer / 'Cargo.lock').read_bytes()).hexdigest(),
              'source_sha256': {name: hashlib.sha256((ROOT / 'source' / name).read_bytes()).hexdigest()
                                for name in ('index.md', 'use.md')},
              'scope': 'Isolated clones via local Git transport; cached dependency fetch; no model call, anonymous GitHub clone or public registry install.'}
    (out / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'Verification artifacts: {out}')


if __name__ == '__main__':
    main()
