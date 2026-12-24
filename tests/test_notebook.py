"""Contract-backed presentation and navigation; no parser execution claims."""
import copy
import hashlib
import html
from html.parser import HTMLParser
import json
import re
import unittest
from unittest.mock import patch

from test_examples import build, CORE, configure_core


class Blocks(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.current = None
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == "pre":
            self.current = [dict(attrs).get("class", ""), ""]

    def handle_data(self, text):
        if self.current is not None:
            self.current[1] += text

    def handle_endtag(self, tag):
        if tag == "pre":
            self.blocks.append(self.current)
            self.current = None


class Notebook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = configure_core()
        cls.cases, cls.expected, _ = build.contract_data()

    def test_fixture_inputs_policies_values_and_complete_envelopes(self):
        for _, _, keys in build.SCENARIOS:
            for key in keys:
                with self.subTest(case=key):
                    case, expected = self.cases[key], self.expected[key]
                    rendered = build.fixture_panel(key, case, expected)
                    blocks = Blocks(rendered).blocks
                    self.assertEqual(blocks[0][1], case["raw"])
                    named = dict(blocks)
                    result_key = "value" if expected["status"] == "accepted" else "error"
                    self.assertEqual(json.loads(named["returned-value"]), expected[result_key])
                    self.assertEqual(json.loads(named["full-policy"]), expected["report"]["policy"])
                    self.assertEqual(json.dumps(json.loads(blocks[-1][1]), sort_keys=True),
                                     json.dumps(expected, sort_keys=True))
                    for field, state in expected["report"]["checks"].items():
                        self.assertIn(f"checks.{field}</code></dt><dd><code>{state}</code>", rendered)
                    self.assertIn("unknown</code>", rendered)
                    self.assertIn("unavailable</code>", rendered)
                    self.assertIn("not_run</code>", rendered)
                    self.assertIn("Reference fixture / expected report", rendered)

    def test_homepage_excerpt_is_from_ambiguity_expectation(self):
        rendered = build.render("site/index.md", "index.html")
        self.assertIn(html.escape(self.cases["competing_actions"]["raw"]), rendered)
        complete = [json.loads(text) for kind, text in Blocks(rendered).blocks if kind == "raw-envelope"]
        self.assertEqual(complete, [self.expected["competing_actions"]])
        self.assertIn('href="examples.html#competing-candidates"', rendered)
        self.assertIn('checks.effective_syntax</code></dt><dd><code>unknown', rendered)
        self.assertIn('checks.schema</code></dt><dd><code>not_run', rendered)
        self.assertNotRegex(rendered, r'<details\b[^>]*\bopen\b')
        self.assertLess(rendered.index('id="start-with-your-language"'),
                        rendered.index('data-case="competing_actions"'))
        self.assertNotIn("public release planned for 1 October 2026", rendered)
        self.assertNotIn("Release status and outstanding checks", rendered)
        self.assertNotIn("Until registry installation is verified", rendered)
        self.assertIn("Reference fixture / expected report", rendered)
        self.assertIn("Not established", rendered)
        self.assertIn("Keep your SDK", rendered)
        self.assertIn('href="valid-json-is-not-an-accepted-action.html"', rendered)
        fixture = rendered.split('data-case="competing_actions"', 1)[1]
        self.assertLess(fixture.index('Rejection · no value returned'), fixture.index('<details'))
        self.assertRegex(rendered, r'(?s)<details><summary>[^<]+</summary><pre class="raw-envelope".*?</details>')

    def test_homepage_loads_local_versioned_parser_after_copy_controls(self):
        rendered = build.render("site/index.md", "index.html")
        scripts = re.findall(r'<script[^>]*>', rendered)
        self.assertEqual(scripts[:-1],
                         ['<script type="application/ld+json">'] * 2 + ['<script src="copy.js" defer>'])
        version = hashlib.sha256((build.SOURCE / "demo.js").read_bytes()).hexdigest()[:16]
        wasm = hashlib.sha256((build.SOURCE / "parser.wasm").read_bytes()).hexdigest()
        data = build.demo_data()
        self.assertEqual(json.loads(data), {"cases": list(self.cases.values()), "expected": self.expected})
        cases = hashlib.sha256(data).hexdigest()
        self.assertEqual(scripts[-1], f'<script src="demo.js?v={version}" data-wasm="{wasm}" '
                                     f'data-cases="{cases}" defer>')
        self.assertNotIn('demo.js', build.render("site/install.md", "install.html"))

    def test_review_rejection_is_visible_without_javascript(self):
        rendered = build.render("site/index.md", "index.html")
        raw = html.unescape(re.search(r'<textarea id="raw"[^>]*>(.*?)</textarea>', rendered, re.S)[1])
        self.assertEqual(json.loads(raw), {"items": []})
        self.assertEqual(json.loads(raw, object_pairs_hook=list),
                         [('items', [[('severity', 'high'), ('line', 3)]]), ('items', [])])
        self.assertIn('<code id="value">duplicate_key</code>', rendered)
        full = re.search(r'<code id="full-json">(.*?)</code>', rendered, re.S)[1]
        result = json.loads(html.unescape(full))
        self.assertEqual(result, json.loads((build.SOURCE / "review-result.json").read_text()))
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["error"]["code"], "duplicate_key")
        self.assertEqual(result["report"]["checks"]["deserialization"], "not_run")
        self.assertNotIn("value", result)

    def test_recorded_batch_example_matches_tagger(self):
        rendered = build.render("site/index.md", "index.html")
        expected = json.loads((build.SOURCE / "batch-example.json").read_text())
        raw = 'Suggested tags:\n{"tags":["rust","json"],}'
        result = expected["result"]
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["value"], {"tags": ["rust", "json"]})
        report = result["report"]
        self.assertEqual(report["contract_version"], "acceptance-report/0.1")
        start, end = report["selection"]["input_span"]
        self.assertEqual(raw.encode()[start:end], b'{"tags":["rust","json"],}')
        self.assertIn(f'[{start}, {end})', rendered)
        self.assertEqual([op["code"] for op in report["transformations"]["operations"]],
                         ["extract_candidate", "syntax_normalization"])
        self.assertEqual(report["checks"]["original_syntax"], "failed")
        self.assertEqual(report["checks"]["effective_syntax"], "passed")
        for check in ("schema", "application_type", "application_rules"):
            self.assertEqual(report["checks"][check], "not_run")
        section = rendered.split('id="from-model-reply-to-application-code"', 1)[1]
        section = section.split('id="test-the-same-reply-twice"', 1)[0]
        record, command, output, program = [text.rstrip() for _, text in Blocks(section).blocks]
        self.assertEqual(json.loads(record), {"id": "r42", "text": raw})
        self.assertEqual(command, "llmserde-cli batch --file replies.jsonl")
        self.assertEqual(json.loads(output), expected)
        self.assertEqual(expected["id"], "r42")
        from verify_triage import block
        self.assertEqual(program, block("index.md", "python"))
        self.assertIn('llmserde.parse_with_report(text, decoder=decode_tags, capture_error_input=False)', program)
        self.assertIn('application_type_rejected', program)
        self.assertIn('recipes/tests/test_tags.py', section)
        self.assertIn('was_extracted</code> is true only for a Markdown code fence', rendered)

    def test_homepage_links_parser_decisions_to_application_checks(self):
        rendered = build.render("site/index.md", "index.html")
        hero, rest = rendered.split('</section>', 1)
        for target in ('where-llmserde-fits', 'should-the-tool-run'):
            self.assertIn(f'href="#{target}"', hero)
            self.assertIn(f'id="{target}"', rest)
        for anchor in ('your-model-speaks-textyour-application-speaks-types', 'valid-is-not-accepted'):
            self.assertIn(anchor, build.Links(rendered).ids)
        self.assertIn('href="reproduce.html#inspect-a-projection-report"', rest)
        self.assertIn('application_rules: not_run', rest)

    def test_use_revision_labels_match_pinned_sources(self):
        page = build.render("site/use.md", "use.html")
        links = re.findall(r'/blob/([0-9a-f]{40})/[^"]+">(?:typed|core) <code>([0-9a-f]+)</code>', page)
        self.assertEqual(len(links), 2)
        for sha, label in links:
            self.assertTrue(sha.startswith(label))
            self.assertIn(f'checkout --detach {sha}', page)

    def test_rustdoc_flags_do_not_hide_the_projection_guide(self):
        page = build.render("docs/SCHEMA-GUARANTEES.md", "guarantees.html")
        self.assertNotIn('```rust,ignore', page)
        self.assertEqual(page.count('<code class="language-rust">'), 2)
        self.assertIn('<h2 id="projection-report-without-a-grammar">', page)
        self.assertIn('href="#projection-report-without-a-grammar"', page)

    def test_homepage_distinguishes_replay_from_reference_comparison(self):
        rendered = build.render("site/index.md", "index.html")
        self.assertLess(rendered.index('id="from-model-reply-to-application-code"'),
                        rendered.index('id="test-the-same-reply-twice"'))
        self.assertLess(rendered.index('id="test-the-same-reply-twice"'),
                        rendered.index('id="start-with-your-language"'))
        self.assertIn("The file includes the raw reply", rendered)
        self.assertIn("reviewed expectations", rendered)
        self.assertRegex(rendered, r"using the same build\s+and options")
        self.assertIn(f"Run {len(self.cases)} conformance cases", rendered)
        for link in ("#try", "examples.html#normalized", "reproduce.html#recheck-captured-output",
                     "reproduce.html#replay-the-acceptance-contract-envelopes",
                     f"{build.SOURCE_BASE}contract/expected-envelopes.json"):
            self.assertIn(f'href="{link}"', rendered)
        self.assertIn("not shipped", rendered)
        self.assertRegex(rendered, r"runtime\s+validation in their own languages")
        self.assertRegex(rendered, r"does not replay or undo the\s+real tool action")

    def test_mcp_example_is_in_its_own_article(self):
        rendered = build.render("site/index.md", "index.html")
        self.assertNotIn("ForecastArgs", rendered)
        self.assertNotIn("Boston", rendered)
        self.assertLess(rendered.index('id="from-model-arguments-to-an-mcp-tool-call"'),
                        rendered.index('href="valid-json-is-not-an-accepted-action.html"'))
        article = build.render("site/valid-json-is-not-an-accepted-action.md",
                               "valid-json-is-not-an-accepted-action.html")
        self.assertIn("ForecastArgs", article)
        self.assertIn('{"location":"Boston, MA","days":3}', html.unescape(article))
        self.assertIn('{"location":"Boston","days":30}', html.unescape(article))
        self.assertIn("one to fourteen days", article)
        self.assertIn("synthetic, in-process SDK exchange", article)
        self.assertIn("no shipped LLMSerde MCP adapter", article)
        self.assertRegex(article, r"zero tool calls\s+are dispatched")
        self.assertIn('id="replay-the-decision-not-the-action"', article)
        self.assertIn("--locked --offline", article)
        self.assertIn("-- --exact", article)
        self.assertRegex(article, r"does not\s+automatically intercept calls")

    def test_homepage_language_links_reach_their_quickstarts(self):
        page = build.render("site/index.md", "index.html")
        hero = page.split('</section>', 1)[0]
        guide = build.read_source("docs/GETTING_STARTED.md").decode()
        ids = build.Links(build.render("docs/GETTING_STARTED.md", "getting-started.html")).ids
        for lang, anchor in (("rust", "rust-deserialize-and-inspect"),
                             ("python", "python-compose-a-runtime-decoder"),
                             ("typescript", "typescript-infer-from-runtime-validation")):
            with self.subTest(lang=lang):
                self.assertIn(f'href="getting-started.html#{anchor}"', hero)
                self.assertIn(anchor, ids)
                program = re.search(r"```" + lang + r"\n(.*?)\n```", guide, re.S)[1]
                for fragment in ('{"location":"Boston, MA","days":3}', "ForecastArgs",
                                 '"days":"three"', '"days":3,"days":30'):
                    self.assertIn(fragment, program)

    def test_rust_walkthrough_checks_the_accepted_value(self):
        use = build.read_source("site/use.md").decode()
        program = re.search(r"```rust\n(.*?)\n```", use, re.S)[1]
        self.assertIn('struct Triage { kind: IssueKind, urgent: bool }', program)
        self.assertIn('#[serde(deny_unknown_fields)]', program)
        self.assertIn('let triage: Triage = parsed.value;', program)
        self.assertIn('assert!(needs_review);', program)
        self.assertIn('"schema"], "not_run"', program)
        self.assertNotIn('ForecastArgs', use)
        self.assertNotIn('Boston', use)

    def test_comparison_keeps_other_tools_and_claim_boundaries(self):
        page = build.render('site/index.md', 'index.html')
        for url in ('guarantees.html',
                    'https://docs.pydantic.dev/latest/concepts/models/',
                    'https://python.useinstructor.com/architecture/'):
            self.assertIn(f'href="{url}"', page)
        self.assertIn('Duplicate key', page)
        self.assertIn('contract.html#the-acceptance-envelope', page)
        self.assertRegex(page, r'If your SDK has already decoded the reply, validate that object\s+directly')
        self.assertIn('use.html#run-the-triage-example', page)
        use = build.Links(build.render('site/use.md', 'use.html'))
        self.assertIn('run-the-triage-example', use.ids)

    def test_displayed_triage_controls_are_in_the_execution_check(self):
        from verify_triage import CONTROLS
        source = build.read_source('site/use.md').decode()
        rows = re.findall(r'\| `([^`]+)` \|', source)
        inputs = [raw for raw in rows if raw.startswith('{')]
        self.assertEqual(len(inputs), 4)
        for raw in inputs:
            self.assertIn(raw, CONTROLS)

    def test_named_comparison_is_sourced_and_not_an_executed_benchmark(self):
        use = build.read_source('site/use.md').decode()
        section = use.split('### Compare responsibilities\n', 1)[1]
        for url in (
            'https://platform.claude.com/docs/en/build-with-claude/structured-outputs',
            'https://docs.boundaryml.com/guide/baml-advanced/modular-api',
            'https://docs.boundaryml.com/guide/baml-advanced/checks-and-asserts',
            'https://github.com/mangiucugna/json_repair',
        ):
            self.assertIn(url, section)
        self.assertIn('not a pinned-version, executed comparison', section)
        self.assertRegex(section, r'14 October\s+2026')
        self.assertIn('It may be all you need', section)
        self.assertIn('not a ranking', section)
        comparison = build.render('site/use.md', 'use.html').split('id="compare-responsibilities"', 1)[1]
        self.assertIn('<dl class="ownership-list">', comparison)
        self.assertNotIn('<table', comparison)
        home = build.render('site/index.md', 'index.html')
        self.assertIn('href="use.html#compare-responsibilities"', home)
        self.assertNotIn('<th>Tool and source</th>', home)

    def test_integration_route_preserves_input_and_lifecycle_boundaries(self):
        source = build.read_source('site/ecosystem.md').decode()
        section = source.split('### Choose by what you hold\n', 1)[1].split('\n### ', 1)[0]
        for label in ('Raw text:', 'partial stream', 'decoded object', 'already validated object'):
            self.assertIn(label, section)
        for boundary in ('Provider eligibility', 'Lexical selection',
                         'cannot recover duplicate keys', 'generic JSON value first',
                         'NativeStrict', 'TextAdmission'):
            self.assertIn(boundary, section)
        self.assertIn('check the completion state', section)

    def test_recovery_option_and_host_profile_are_not_invented_core_modes(self):
        source = build.read_source('site/use.md').decode()
        self.assertIn('`repair_truncated`', source)
        self.assertIn('Python uses `repair_truncation`', source)
        self.assertIn('`repairTruncation`', source)
        policies = [e['report']['policy'] for e in self.expected.values()]
        self.assertTrue(any('repair_truncated' in policy for policy in policies))
        article_anchor = 'valid-json-is-not-an-accepted-action.html#the-same-evidence-can-support-different-policies'
        for page in ('use.md', 'ecosystem.md'):
            self.assertIn(article_anchor, build.read_source('site/' + page).decode())

    def test_recent_local_evidence_does_not_replace_historical_identity(self):
        source = build.read_source('site/ecosystem.md').decode()
        self.assertIn('local-qwen-deployment-check-9-october-2026', source)
        self.assertIn('13 October 2026', source)
        self.assertIn('8b936128f0b167a1deadf50c0ed981c5ad008c18/docs/TRANSPORT-VERIFICATION.md', source)
        self.assertIn('not a benchmark', source)

    def test_local_model_route_keeps_transport_and_acceptance_separate(self):
        home = build.render('site/index.md', 'index.html')
        ecosystem = build.render('site/ecosystem.md', 'ecosystem.html')
        anchor = 'using-a-local-model-with-vllm'
        self.assertIn('href="ecosystem.html#provider-surfaces"', home)
        self.assertNotIn('ecosystem.html#using-a-local-model-with-vllm', home)
        self.assertIn(anchor, build.Links(ecosystem).ids)
        self.assertIn('VllmClient', ecosystem)
        self.assertRegex(ecosystem, r'providers converts the protocol; client owns\s+HTTP/SSE;')
        self.assertRegex(ecosystem, r'keep reasoning separate from the object')
        self.assertIn('Those checks do not establish live compatibility', ecosystem)
        self.assertIn('30 cases across 5 wire protocols and 7', ecosystem)
        self.assertIn('27 pass and 3 unsupported', ecosystem)

    def test_ecosystem_exposes_the_whole_family_before_provider_choices(self):
        source = build.read_source('site/ecosystem.md').decode()
        page = build.render('site/ecosystem.md', 'ecosystem.html')
        self.assertLess(page.index('id="repository-responsibilities"'),
                        page.index('id="provider-surfaces"'))
        repos = ('llmserde', 'llmserde-typed', 'llmserde-bindings', 'llmserde-jsonschema',
                 'llmserde-providers', 'llmserde-client', 'llmserde-cli', 'llmserde-conformance')
        for repo in repos:
            with self.subTest(repository=repo):
                self.assertRegex(source, rf'\[{repo}\]\(https://github.com/llmserde/{repo}/tree/[0-9a-f]{{40}}\)')
        for name in ('OpenAiClient', 'ResponsesClient', 'AnthropicClient', 'GoogleClient',
                     'MistralClient', 'OllamaClient', 'OllamaNativeClient', 'LlamaCppClient', 'VllmClient'):
            self.assertIn(f'<code>{name}</code>', page)
        for name in ('Hugging Face', 'Qwen', 'Kimi'):
            self.assertIn(name, page)
        self.assertIn('not new wire protocols', page)
        self.assertRegex(page, r'not a claim of full API coverage')
        self.assertIn('not shipped', page)
        self.assertRegex(page, r'not a complete archive of original events or bytes')

    def test_mirror_links_identify_the_same_distribution_as_the_replay_instructions(self):
        reproduce = build.Links(build.render('docs/REPRODUCE.md', 'reproduce.html'))
        mirror = 'https://github.com/llmserde/llmserde-conformance'
        records = [href for href in reproduce.links
                   if re.fullmatch(rf'{re.escape(mirror)}/blob/[0-9a-f]{{40}}/SOURCE\.json', href)]
        # The replay notes also retain links to dated historical distributions.
        current = re.findall(r'\[current mirrored source record\]\(([^)]+)\)',
                             build.read_source('docs/REPRODUCE.md').decode())
        self.assertEqual(len(current), 1)
        self.assertIn(current[0].replace('https://github.com/llmserde-org/',
                                         'https://github.com/llmserde/'), records)
        revision = current[0].split('/')[-2]
        for name in ('ecosystem', 'contract', 'implement'):
            with self.subTest(page=name):
                links = build.Links(build.render(f'site/{name}.md', f'{name}.html')).links
                self.assertIn('reproduce.html#replay-the-provider-corpus', links)
                mirror_links = [href for href in links if href.startswith(mirror + '/')]
                if name == 'ecosystem':
                    self.assertIn(f'{mirror}/tree/{revision}', mirror_links)
                for href in mirror_links:
                    self.assertRegex(href, rf'^{re.escape(mirror)}/(?:tree|blob)/{revision}(?:/|$)')

    def test_schema_example_exposes_projection_without_claiming_validation(self):
        from verify_triage import block
        from verify_schema import SCHEMA_SHA, CONTROLS
        source = build.read_source('site/ecosystem.md').decode()
        program, manifest = block('ecosystem.md', 'rust'), block('ecosystem.md', 'toml')
        self.assertIn('original.clone(), Default::default()', program)
        self.assertIn('original["required"], json!(["summary"])', program)
        self.assertIn('projected.schema["required"], json!(["assignee", "summary"])', program)
        self.assertIn('projected.issues', program)
        self.assertNotIn('jsonschema::options', program)
        self.assertIn('jsonschema::options', CONTROLS)
        self.assertNotIn('llmserde-client', manifest)
        self.assertIn(f'checkout --detach {SCHEMA_SHA}', source)
        self.assertRegex(source, r'This code performs no instance validation')
        self.assertIn('public registry install or a provider-enforcement test', source)

    def test_projection_report_discloses_reference_expansion_limits(self):
        source = build.read_source('site/contract.md').decode()
        self.assertNotIn('reports each change', source)
        self.assertIn('Reference expansion is summarized', source)
        self.assertIn('not exhaustively itemized', source)
        self.assertIn('Keep the original schema for instance validation', source)

    def test_portability_follows_the_first_object_without_replacing_the_trial(self):
        home = build.render('site/index.md', 'index.html')
        self.assertLess(home.index('id="start-with-your-language"'),
                        home.index('id="change-the-provider-keep-the-application-contract"'))
        self.assertIn('href="provider-contract.html"', home)
        self.assertIn('The example uses synthetic replies.', home)
        self.assertRegex(home, r'checks that still need a live deployment')
        self.assertIn('href="compatibility.html"', home)
        self.assertIn('href="rfcs/index.html"', home)
        for name in ('ecosystem', 'use', 'project'):
            with self.subTest(page=name):
                self.assertIn('href="provider-contract.html"',
                              build.render(f'site/{name}.md', f'{name}.html'))

    def test_portability_excerpt_is_real_application_code_with_independent_checks(self):
        from verify_portability import example
        program, manifest = example()
        self.assertIn('fn accept_triage(', program)
        self.assertIn('from_llm_with_report::<Triage>(text, Default::default())?', program)
        self.assertIn('validator.is_valid(&serde_json::to_value(&parsed.value)?)', program)
        self.assertIn('application rule: only a bug may be urgent', program)
        self.assertIn('parsed.report.checks["schema"], "not_run"', program)
        self.assertIn('parsed.report.checks["application_rules"], "not_run"', program)
        for adapter in ('OpenAi', 'Anthropic', 'Mistral', 'OllamaChat', 'Vllm'):
            self.assertIn(f'check::<{adapter}>', program)
        self.assertNotIn('llmserde-client', manifest)
        self.assertIn('jsonschema = { version = "0.49", default-features = false }', manifest)

    def test_fit_and_language_boundaries_are_visible_before_integration(self):
        home = build.render('site/index.md', 'index.html')
        self.assertLess(home.index('Already getting typed objects from your SDK?'),
                        home.index('id="start-with-your-language"'))
        self.assertIn('Re-encoding it cannot recover a duplicate key', home)
        self.assertIn('Rust provider codecs', home)
        self.assertRegex(home, r'Python and Node use your SDK\s+for provider requests and transport')
        self.assertNotIn('moving your application contract into its SDK', home)

    def test_binding_validation_is_separate_from_report_evidence(self):
        contract = build.render('site/contract.md', 'contract.html')
        # This source-only reference has no published page or search metadata.
        with patch.dict(build.PAGE_METADATA, {'integration-reference.html': ('Integration reference', '')}):
            reference = build.render('docs/INTEGRATION-REFERENCE.md', 'integration-reference.html')
        self.assertIn('checks.schema: not_run', contract)
        self.assertIn('convenience API without a report', contract)
        self.assertIn('id="python-and-node-entry-points"', reference)
        self.assertIn('No acceptance report', reference)
        self.assertIn('JSON5 fallback is disabled', reference)
        self.assertNotIn('Only strict JSON syntax is accepted', reference)

    def test_portability_controls_and_dependency_caveats_are_visible(self):
        page = build.render('site/provider-contract.md', 'provider-contract.html')
        self.assertIn('structurally equal parser reports', page)
        self.assertIn('not a byte-serialization guarantee', page)
        self.assertIn('verifier assertions', page)
        self.assertIn('Valid type and schema', page)
        self.assertIn('without a completion reason', page)
        project = build.render('site/project.md', 'project.html')
        self.assertIn('id="before-you-depend-on-it"', project)
        self.assertIn(f'{build.SOURCE_BASE}COMPATIBILITY_POLICY.md', project)
        self.assertIn('No response-time commitment', project)

    def test_local_execution_names_deployments_without_promoting_the_corpus(self):
        evidence = build.render('docs/PUBLIC-EVIDENCE.md', 'evidence.html')
        replay = 'reproduce.html#replay-an-airllm-receiving-note'
        self.assertIn('AirLLM 4.0.1', evidence)
        self.assertIn(f'href="{replay}"', evidence)
        self.assertIn('Unlisted live deployments and universal enforcement', evidence)
        execution = build.render('docs/ACCEPTANCE-VERIFICATION.md', 'acceptance-evidence.html')
        self.assertIn('Ollama-distributed', execution)
        self.assertIn('0f3a71be1', execution)
        self.assertIn('not a published corpus asset', execution)
        ecosystem = build.render('site/ecosystem.md', 'ecosystem.html')
        self.assertIn('acceptance-evidence.html#local-qwen-deployment-check-9-october-2026', ecosystem)
        self.assertIn(f'href="{replay}"', ecosystem)
        board = build.render('docs/PROVIDER-COMPATIBILITY.md', 'compatibility.html')
        self.assertIn(f'href="{replay}"', board)
        reproduce = build.render('docs/REPRODUCE.md', 'reproduce.html')
        self.assertIn(replay.split('#')[1], build.Links(reproduce).ids)
        for filename in ('capture.json', 'verified-run.json', 'replay.py', 'generate.py', 'checkpoint.py'):
            self.assertIn(f'{build.SOURCE_BASE}examples/airllm_receiving/{filename}', reproduce)

    def test_airllm_reader_claims_match_the_two_pinned_observations(self):
        directory = 'examples/airllm_receiving/'
        original = json.loads(build.read_source(directory + 'capture.json'))
        repeat = json.loads(build.read_source(directory + 'verified-run.json'))
        page = build.render('docs/REPRODUCE.md', 'reproduce.html')
        runtime = original['runtime']
        gib = 1024 ** 3
        for field in ('device_total_bytes', 'peak_torch_reserved_bytes'):
            self.assertIn(f'{runtime[field] / gib:.2f} GiB', page)
        order = next(case for case in original['cases'] if case['id'] == 'with-order')
        self.assertIn(f'{len(order["new_token_ids"])}-token', page)
        self.assertIn(f'{order["generation_seconds"]:.2f} seconds', page)
        self.assertIn(f'{repeat["runtime"]["weight_bytes"]:,} bytes', page)
        missing = next(case for case in repeat['cases'] if case['id'] == 'missing-order')
        ecosystem = build.render('site/ecosystem.md', 'ecosystem.html')
        self.assertIn(json.loads(missing['text'])['order_ref'], ecosystem)
        self.assertIn('one-entry example order', ecosystem)

    def test_trials_declare_msrv_and_bound_native_evidence(self):
        from verify_triage import block
        for page in ('use.md', 'ecosystem.md', 'provider-contract.md'):
            with self.subTest(page=page):
                manifest = block(page, 'toml')
                self.assertIn('rust-version = "1.88"', manifest)
                self.assertIn('resolver = "3"', manifest)
        page = build.render('site/provider-contract.md', 'provider-contract.html')
        self.assertIn('Rejected by this <code>Triage</code> type', page)
        self.assertRegex(page, r'no guard over that\s+canonical response alone')
        ecosystem = build.render('site/ecosystem.md', 'ecosystem.html')
        self.assertIn('oMLX has a named Rust client configuration', ecosystem)
        self.assertIn('not a dedicated CLI', ecosystem)

    def test_portability_page_bounds_support_and_evidence(self):
        page = build.render('site/provider-contract.md', 'provider-contract.html')
        self.assertIn('application code defined below', page)
        self.assertRegex(page, r'synthetic\s+replies')
        self.assertIn('not a complete refusal policy', page)
        self.assertRegex(page, r'not an anonymous registry install or live\s+provider test')
        self.assertIn('schema-less <code>JsonObject</code>', page)
        self.assertIn('rejects strict tool enforcement', page)
        self.assertIn('not another <code>ProviderClient</code>', page)
        self.assertRegex(page, r'runtime decoders, not bindings for those clients')
        self.assertIn('not every earlier provider conversion', page)
        self.assertIn('Switching providers does not inherently', page)
        self.assertIn('href="ecosystem.html#provider-surfaces"', page)
        self.assertIn('href="ecosystem.html#a-projection-can-change-what-is-required"', page)
        self.assertIn('href="use.html#run-the-triage-example"', page)
        self.assertIn('<strong>before and after</strong>', page)
        self.assertNotIn('**before and after**', page)
        self.assertNotIn('[MCP host recipe](', page)
        self.assertNotIn('<script', page)

    def test_portability_verifier_has_discriminating_negative_controls(self):
        from verify_portability import CONTROLS
        for needle in ('stricter_validator', 'original schema rejected',
                       'application rule: only a bug may be urgent',
                       '"value_policy"', '"selection"', '"syntax_normalization"',
                       '"max_tokens"', 'FinishReason::ContentFilter',
                       'ConvertError::UnsupportedFeature', 'reasoning_content',
                       'original inputs unchanged'):
            with self.subTest(control=needle):
                self.assertIn(needle, CONTROLS)

    def test_site_owned_pinned_source_links_resolve_to_local_git_objects(self):
        checked = set()
        for page in build.SOURCE.glob('*.md'):
            for repo, kind, sha, path in re.findall(
                    r'https://github.com/llmserde/([\w.-]+)/(blob|tree)/([0-9a-f]{40})(/[^\s)#]*)?',
                    page.read_text()):
                checkout = CORE.parent / repo
                if not (checkout / '.git').exists():
                    self.skipTest(f'{repo} checkout needed to verify pinned source links')
                object_name = sha + ':' + path.removeprefix('/')
                with self.subTest(page=page.name, target=object_name):
                    self.assertEqual(build.git(checkout, 'cat-file', '-t', object_name), kind)
                checked.add(repo)
        self.assertGreaterEqual(len(checked), 8)

    def test_mcp_article_inputs_match_the_pinned_recipe(self):
        client = CORE.parent / 'llmserde-client'
        if not (client / '.git').exists():
            self.skipTest('the client checkout is needed to verify recipe fixtures')
        article = build.read_source('site/valid-json-is-not-an-accepted-action.md').decode()
        for source in (article,):
            sha = re.search(r'llmserde-client/tree/([0-9a-f]{40})/recipes/mcp-host', source)[1]
            for name in ('case1_accepted.json', 'case4_schema_violation.json'):
                frames = json.loads(build.git(client, 'show',
                    f'{sha}:recipes/mcp-host/fixtures/{name}'))
                arguments = []
                for frame in frames:
                    if not frame.startswith('data: ') or frame == 'data: [DONE]':
                        continue
                    event = json.loads(frame.removeprefix('data: '))
                    for choice in event.get('choices', []):
                        for call in choice.get('delta', {}).get('tool_calls', []):
                            arguments.append(call.get('function', {}).get('arguments', ''))
                self.assertTrue(arguments, f'{name} must contain tool argument fragments')
                self.assertIn(''.join(arguments), source)

    def test_case_to_contract_and_typed_workflow_routes(self):
        rendered = build.render("site/examples.md", "examples.html")
        contract = build.Links(build.render("docs/rfcs/0004-acceptance-report.md",
                                            "rfcs/0004-acceptance-report.html"))
        for _, _, keys in build.SCENARIOS:
            for key in keys:
                anchor, title = build.CASE_CLAUSES[key]
                self.assertIn(anchor, contract.ids)
                self.assertIn(f'href="rfcs/0004-acceptance-report.html#{anchor}"', rendered)
                self.assertIn(html.escape(title), rendered)
        self.assertEqual(len(build.SCENARIOS), 5)
        self.assertIn('href="use.html#choose-your-language"', rendered)
        self.assertIn('href="use.html#one-object-one-report"', rendered)
        self.assertIn('Remove credentials and personal data before sharing', rendered)

    def test_trial_previews_outcomes_and_languages_before_setup(self):
        page = build.render('site/use.md', 'use.html')
        home = build.render('site/index.md', 'index.html')
        self.assertIn('<a href="use.html#choose-your-language">Try it in your language', home)
        self.assertLess(page.index('id="choose-your-language"'),
                        page.index('id="one-object-one-report"'))
        self.assertLess(page.index('here is what you should observe'),
                        page.index('id="run-the-triage-example"'))
        self.assertLess(page.index('id="same-type-different-decisions"'),
                        page.index('id="run-the-triage-example"'))
        for label in ('A usable object.', 'A refused type mismatch.', 'No silent choice.'):
            self.assertIn(label, page)
        self.assertIn('application_type', build.render('docs/GETTING_STARTED.md', 'getting-started.html'))

    def test_trial_defaults_to_cargo_and_preserves_the_source_setup(self):
        page = html.unescape(build.render('site/use.md', 'use.html'))
        trial = page.split('id="run-the-triage-example"', 1)[1]
        setup, remainder = trial.split('<details>', 1)
        source, program = remainder.split('</details>', 1)
        self.assertIn("cargo new --bin triage-demo\ncd triage-demo\n"
                      "cargo add 'llmserde-typed@=0.1.0'\ncargo add serde --features derive", setup)
        self.assertNotIn('git clone', setup)
        self.assertEqual(source.count('git clone https://github.com/llmserde/'), 4)
        self.assertIn('llmserde-typed = { path = "../llmserde-typed" }', source)
        self.assertIn('fn main()', program)
        self.assertIn('cargo run --locked --offline', program)

    def test_trial_executes_the_previewed_refusals(self):
        from verify_triage import block
        program = block('use.md', 'rust')
        for check in ('refusal.error["stage"], "deserialization"',
                      'ambiguous.error["code"], "ambiguous_candidates"',
                      'ambiguous.report.checks["deserialization"], "not_run"',
                      'parsed.report.disposition, "accepted"'):
            self.assertIn('assert_eq!(' + check + ');', program)

    def test_language_tasks_include_setup_and_expected_decisions(self):
        source = build.read_source("docs/GETTING_STARTED.md").decode()
        rendered = build.render("docs/GETTING_STARTED.md", "getting-started.html")
        sections = (
            ("Rust: deserialize and inspect", "cargo add 'llmserde-typed@=0.1.0'", "rejected at deserialization"),
            ("Python: compose a runtime decoder", "pip install llmserde==0.1.0", "application_type_rejected"),
            ("TypeScript: infer from runtime validation", "npm install --save-exact llmserde@0.1.0", "application_type_rejected"),
        )
        for heading, install, result in sections:
            section = source.split("## " + heading + "\n", 1)[1].split("\n## ", 1)[0]
            self.assertIn(install, section)
            self.assertIn("#install", section)
            self.assertIn(result, section)
            self.assertIn("Boston, MA: 3 days", section)
        self.assertIn("llmserde/report.js", rendered)
        self.assertIn("fn main()", rendered)
        self.assertNotIn("llmserde-providers", source.split("cargo new llmserde-example", 1)[1].split("```", 1)[0])

    def test_parser_evidence_precedes_optional_ecosystem_suites(self):
        rendered = build.render("docs/PUBLIC-EVIDENCE.md", "evidence.html")
        self.assertLess(rendered.index("Parser acceptance envelopes"), rendered.index("Provider corpus"))
        self.assertIn('href="reproduce.html#replay-the-acceptance-contract-envelopes"', rendered)
        self.assertIn("structural equality", rendered)
        self.assertNotIn("byte-for-byte", rendered)

    def test_practical_article_has_pinned_recipe_sources_and_bounded_claims(self):
        rendered = build.render("site/valid-json-is-not-an-accepted-action.md",
                                "valid-json-is-not-an-accepted-action.html")
        links = build.Links(rendered).links
        sibling_links = [link for link in links if '/llmserde-client/' in link or '/llmserde-providers/' in link]
        self.assertEqual(len(set(sibling_links)), 2)
        for link in sibling_links:
            self.assertRegex(link, r'/tree/[0-9a-f]{40}/')
        self.assertIn("ordinary schema validator", rendered)
        self.assertIn("For ordinary model text", rendered)
        self.assertNotIn("llmserde-marketing", rendered)

    def test_malicious_looking_fixture_data_stays_text(self):
        attack = '</code></pre><script>alert("x")</script><img src=x onerror=alert(1)> & é'
        case = {**self.cases["clean"], "raw": attack}
        expected = copy.deepcopy(self.expected["clean"])
        expected["value"] = {"text": attack}
        rendered = build.fixture_panel("clean", case, expected)
        parsed = Blocks(rendered)
        self.assertNotIn("script", parsed.tags)
        self.assertNotIn("img", parsed.tags)
        self.assertEqual(parsed.blocks[0][1], attack)
        self.assertEqual(json.loads(parsed.blocks[-1][1]), expected)

    def test_case_urls_and_pinned_sources(self):
        rendered = build.render("site/examples.md", "examples.html")
        links = build.Links(rendered)
        for anchor, _, _ in build.SCENARIOS:
            self.assertIn(anchor, links.ids)
            self.assertIn("#" + anchor, links.links)
        for name in ("acceptance-cases.json", "expected-envelopes.json", "acceptance-report.schema.json"):
            self.assertIn(f"/blob/{self.sha}/contract/{name}", rendered)
        self.assertIn(f"/blob/{build.site_head()}/source/examples.md", rendered)

    def test_rfc_heading_ids_and_canonical_paragraphs_are_preserved(self):
        for source, destination in build.PAGES.items():
            if not source.startswith("docs/rfcs/"):
                continue
            with self.subTest(source=source):
                text = build.read_source(source).decode()
                original = build.markdown.markdown(build.visible_rust_examples(text),
                    extensions=["fenced_code", "tables", "toc"])
                rendered = build.render(source, destination)
                self.assertTrue(build.Links(original).ids <= build.Links(rendered).ids)
                for anchor in re.findall(r'<h[2-6] id="([^"]+)"', original):
                    self.assertIn(f'class="heading-link" href="#{anchor}"', rendered)
                # Every canonical paragraph remains, after ordinary link rewriting.
                original = re.sub(r'href="([^"]+)"',
                    lambda m: build.rewrite_link(m, source, destination), build.public_project_links(original))
                for paragraph in re.findall(r"<p>.*?</p>", original, flags=re.S):
                    self.assertIn(paragraph, rendered)
                self.assertIn(f"/blob/{self.sha}/{source}", rendered)

    def test_language_expansion_is_a_draft_not_missing_current_bindings(self):
        source = "docs/rfcs/0006-typed-admission-across-languages.md"
        rendered = build.render(source, "rfcs/0006-typed-admission-across-languages.html")
        self.assertIn("open for community review", rendered)
        self.assertIn('id="decision-status-and-feedback"', rendered)
        self.assertIn('id="performance-evidence"', rendered)
        self.assertIn("No C ABI", rendered)
        self.assertNotIn("no non-Rust typed binding exists", rendered)
        self.assertNotIn("Every other language has nothing", rendered)
        for page in ("ecosystem", "implement"):
            with self.subTest(page=page):
                text = build.render(f"site/{page}.md", f"{page}.html")
                self.assertIn("0006-typed-admission-across-languages.html#decision-status-and-feedback", text)
                self.assertIn("first release", text)
                self.assertNotIn("<script", text)

    def test_rfc_entry_point_contents_and_status_separation(self):
        index = build.render("docs/rfcs/README.md", "rfcs/index.html")
        self.assertIn("How does a value reach my application?", index)
        self.assertIn("draft proposal", index)
        rfc = build.render("docs/rfcs/0004-acceptance-report.md", "rfcs/0004-acceptance-report.html")
        for label in ("On this page", "Core package", "Report contract",
                      "Normative clause"):
            self.assertIn(label, rfc)
        self.assertIn('href="#select-once-then-decode"', rfc)

    def test_long_guide_navigation_preserves_intro_and_resolves_sections(self):
        rendered = build.render("docs/GETTING_STARTED.md", "getting-started.html")
        contents = re.search(r'<nav class="toc"[^>]*>(.*?)</nav>', rendered, re.S)[1]
        links = build.Links(contents).links
        ids = build.Links(rendered).ids
        self.assertTrue(links)
        self.assertTrue(all(link.startswith("#") and link[1:] in ids for link in links))
        self.assertIn("On this page", contents)
        self.assertIn('class="doc-layout"', rendered)
        self.assertIn('01 / Application authors', rendered)

    def test_code_regions_are_keyboard_reachable_without_duplicate_attributes(self):
        for source, destination in (("site/index.md", "index.html"),
                                    ("site/examples.md", "examples.html"),
                                    ("docs/GETTING_STARTED.md", "getting-started.html")):
            with self.subTest(page=destination):
                rendered = build.render(source, destination)
                blocks = re.findall(r'<pre\b([^>]*)>', rendered)
                self.assertTrue(blocks)
                self.assertTrue(all(attrs.count('tabindex="0"') == 1 for attrs in blocks))

    def test_chronology_follows_pinned_decision_records(self):
        paths = ["docs/rfcs/0003-launch-scope-and-responses-transport.md",
                 "docs/rfcs/0004-acceptance-report.md"]
        original = build.read_source
        for decision_date, warned in (("2026-10-01", True), ("2026-09-19", False),
                                      ("2026-09-20", False), ("2027-01-01", True)):
            records = {paths[0]: f"# RFC 0003\nStatus: accepted\nAccepted: {decision_date} by maintainer\n",
                       paths[1]: f"# RFC 0004\n- Status: accepted {decision_date} by maintainer\n"}
            def read(path):
                if path in records:
                    return records[path].encode()
                return original(path)
            with self.subTest(date=decision_date), patch.object(build, "read_source", side_effect=read):
                for path in [*paths, "docs/rfcs/README.md"]:
                    rendered = build.document_metadata(path, read(path).decode())
                    self.assertEqual("Chronology unresolved" in rendered, warned)
                    if warned:
                        self.assertIn(build.REVIEW_DATE.isoformat(), rendered)
                        self.assertIn(build.CORE_SHA, rendered)
                        for record in (paths if path.endswith("README.md") else [path]):
                            self.assertIn(build.SOURCE_BASE + record, rendered)
                        self.assertIn(decision_date, rendered)
                directory = build.rfc_directory()
                self.assertEqual("That date is not an established past event" in directory, warned)

    def test_chronology_ignores_proposal_dates_and_lists_only_affected_rfc(self):
        self.assertEqual(build.future_acceptance_dates(
            "Status: draft proposal for 2027-01-01\nDate: 2027-01-01"), [])
        original = build.read_source
        paths = [p for p in build.PAGES if re.match(r'docs/rfcs/\d{4}-', p)]
        affected = next(p for p in paths if '/0004-' in p)
        def read(path):
            if path in paths:
                return ("Status: accepted " + ("2027-01-01" if path == affected else "2026-09-19")).encode()
            return original(path)
        with patch.object(build, "read_source", side_effect=read):
            notice = build.chronology_notice("docs/rfcs/README.md", "# RFC index")
            self.assertIn(build.SOURCE_BASE + affected, notice)
            self.assertEqual(notice.count('<li>'), 1)

    def test_inconsistent_fixture_policy_is_refused(self):
        original = build.read_source
        damaged = copy.deepcopy(self.expected)
        damaged["repair"]["report"]["policy"]["repair_truncated"] = False
        def read(name):
            return json.dumps(damaged).encode() if name == "contract/expected-envelopes.json" else original(name)
        with patch.object(build, "read_source", side_effect=read):
            with self.assertRaisesRegex(ValueError, "configuration mismatch"):
                build.contract_data()

    def test_absolute_core_source_links_use_the_pinned_identity(self):
        match = re.match(r'href="([^"]+)"',
            'href="https://github.com/llmserde/llmserde/blob/main/contract/expected-envelopes.json"')
        self.assertEqual(build.rewrite_link(match, "docs/GETTING_STARTED.md", "getting-started.html"),
            f'href="{build.SOURCE_BASE}contract/expected-envelopes.json"')
