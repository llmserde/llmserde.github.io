"""Run the Integrate page's exact schema-only example from local source.

Opt-in execution check, not a website build input. Cargo dependencies must be
cached. Temporary consumers and the execution record remain under /tmp.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from verify_triage import ROOT, block, git, identified

SCHEMA_SHA = 'f47938dc2ba89cb6c17ab1df7f60365f776962f6'
CONTROLS = r'''
    use llmserde_jsonschema::{GrammarEffect, GrammarIssueScope};
    let validator = jsonschema::options()
        .with_draft(jsonschema::Draft::Draft202012)
        .build(&original)?;
    let projection_validator = jsonschema::options()
        .with_draft(jsonschema::Draft::Draft202012)
        .build(&projected.schema)?;
    let unassigned = json!({"summary":"Auth failures spiked"});
    let assigned = json!({"summary":"Auth failures spiked", "assignee":"on-call"});
    assert!(validator.is_valid(&unassigned));
    assert!(!projection_validator.is_valid(&unassigned));
    assert!(validator.is_valid(&assigned));
    assert!(projection_validator.is_valid(&assigned));
    for invalid in [json!({}), json!({"summary":true}), json!({"summary":"x", "assignee":3})] {
        assert!(!validator.is_valid(&invalid));
        assert!(!projection_validator.is_valid(&invalid));
    }
    assert_eq!(original.as_object().unwrap().len(), 3);
    assert_eq!(projected.issues.len(), 2);
    for (code, pointer, effect) in [
        ("object_sealed", "/additionalProperties", GrammarEffect::Strengthened),
        ("required_set_changed", "/required", GrammarEffect::Changed),
    ] {
        let issue = projected.issues.iter().find(|issue| issue.code == code).unwrap();
        assert_eq!(issue.pointer, pointer);
        assert_eq!(issue.scope, GrammarIssueScope::InputSchema);
        assert_eq!(issue.effect, effect);
    }
    println!("PASS: original vs projection instance decisions, invalid controls, exact report scope");
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, default=ROOT.parent)
    args = parser.parse_args()
    source = args.sources.resolve() / 'llmserde-jsonschema'
    identified(source, SCHEMA_SHA)
    page = ROOT / 'source/ecosystem.md'
    assert f'git -C llmserde-jsonschema checkout --detach {SCHEMA_SHA}' in page.read_text()
    program, manifest = block('ecosystem.md', 'rust'), block('ecosystem.md', 'toml') + '\n'
    out = Path(tempfile.mkdtemp(prefix='llmserde-schema-check-'))
    subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', '--no-checkout',
                    str(source), str(out / 'llmserde-jsonschema')], check=True)
    git(out / 'llmserde-jsonschema', 'checkout', '--quiet', '--detach', SCHEMA_SHA)
    consumer = out / 'schema-demo'
    (consumer / 'src').mkdir(parents=True)
    (consumer / 'Cargo.toml').write_text(manifest)
    (consumer / 'src/main.rs').write_text(program + '\n')
    env = dict(os.environ, CARGO_TARGET_DIR=str(out / 'target'))
    records = []

    def run(command):
        result = subprocess.run(command, cwd=consumer, env=env, text=True,
                                capture_output=True)
        records.append({'command': command, 'stdout': result.stdout, 'stderr': result.stderr})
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
    for forbidden in ('llmserde v', 'llmserde-typed', 'llmserde-client', 'llmserde-providers',
                      'reqwest', 'rustls', 'tokio'):
        assert forbidden not in graph, forbidden
    output = run(['cargo', 'run', '--locked', '--offline'])
    assert 'object_sealed' in output and 'required_set_changed' in output
    app_lock = hashlib.sha256((consumer / 'Cargo.lock').read_bytes()).hexdigest()
    # The original program does not run a validator. This additional consumer
    # independently checks the difference claimed in the surrounding prose.
    (consumer / 'Cargo.toml').write_text(
        manifest + 'jsonschema = { version = "0.49", default-features = false }\n')
    assert program.count('    Ok(())') == 1
    (consumer / 'src/main.rs').write_text(program.replace('    Ok(())', CONTROLS + '\n    Ok(())') + '\n')
    run(['cargo', 'generate-lockfile', '--offline'])
    run(['cargo', 'run', '--locked', '--offline'])
    identified(source, SCHEMA_SHA)
    result = {
        'schema_source': SCHEMA_SHA, 'site_source': git(ROOT, 'rev-parse', 'HEAD'),
        'site_dirty': bool(git(ROOT, 'status', '--porcelain')),
        'page_sha256': hashlib.sha256(page.read_bytes()).hexdigest(),
        'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'documented_cargo_lock_sha256': app_lock,
        'control_cargo_lock_sha256': hashlib.sha256((consumer / 'Cargo.lock').read_bytes()).hexdigest(),
        'commands': records,
        'scope': 'Isolated local source clone; cached dependencies; no public install, anonymous clone, model request or provider-enforcement check.',
    }
    (out / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(f'Verification artifacts: {out}')


if __name__ == '__main__':
    main()
