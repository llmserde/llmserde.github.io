(async () => {
  'use strict';

  const byId = id => document.getElementById(id);

  // The host gives the Rust parser the UTF-8 bytes of the editor text.
  function makeParser(wasm) {
    let api = new WebAssembly.Instance(wasm).exports;
    const encoder = new TextEncoder();
    const decoder = new TextDecoder('utf-8', { fatal: true });
    const selections = { reject_ambiguous: 0, first: 1, last: 2 };
    return function parse(raw, policy) {
      const bytes = raw.length <= 65536 && encoder.encode(raw);
      if (!bytes || bytes.length > 65536) throw new Error('This demo accepts up to 64 KiB of reply text.');
      const flags = (policy.repair_truncation ? 1 : 0) | (policy.salvage_nested ? 2 : 0)
        | (selections[policy.candidate_selection] << 2);
      try {
        const offset = api.input(bytes.length);
        new Uint8Array(api.memory.buffer, offset, bytes.length).set(bytes);
        const ptr = api.parse(flags);
        const json = decoder.decode(new Uint8Array(api.memory.buffer, ptr, api.length()));
        return {
          json,
          envelope: JSON.parse(json)
        };
      } catch (e) {
        api = new WebAssembly.Instance(wasm).exports;
        throw new Error('The parser could not process this input. No decision is available.');
      }
    };
  }

  function optionsFor(c = {}) {
    return {
      candidate_selection: c.selection || 'reject_ambiguous',
      repair_truncation: c.repair === true,
      salvage_nested: c.salvage === true
    };
  }

  function sameJSON(a, b) {
    if (a === b) return true;
    if (a === null || b === null || typeof a !== 'object' || typeof b !== 'object'
        || Array.isArray(a) !== Array.isArray(b)) return false;
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length && keys.every(k => Object.hasOwn(b, k) && sameJSON(a[k], b[k]));
  }
  const box = byId('raw');
  const menu = byId('sample');
  const initial = box.defaultValue;
  const reviewTitle = byId('try-title').textContent;
  const tags = 'Suggested tags:\n{"tags":["rust","json"],}';
  const samples = {
    review: initial,
    finding: initial.replace(',"items":[]', ''),
    emptyReview: '{"items":[]}',
    largeId: '{"source_id":9007199254740993}',
    tags,
    plain: tags.replace(',}', '}'),
    clean: '{"tags":["rust","json"]}',
    fenced: '```json\n{"tags":["rust","json"]}\n```',
    wrongType: '{"tags":"rust"}',
    dupe: '{"tags":["rust"],"tags":["json"]}',
    two: '{"tags":["rust"]} {"tags":["json"]}',
    truncated: '{"tags":["rust","json"',
    custom: ''
  };
  const comparisons = {
    review: ['Remove the empty list', 'finding'],
    finding: ['Restore the duplicate key', 'review'],
    tags: ['Remove trailing comma', 'plain'],
    plain: ['Restore trailing comma', 'tags']
  };
  const explanations = {
    review: byId('insight').textContent,
    finding: 'One list remains. Your application can now validate the finding on line 3.',
    emptyReview: 'One empty list is unambiguous. Your application still checks whether the review finished.',
    largeId: 'Python preserves this integer. JavaScript rounds it. Use a string to keep every digit of an ID.',
    tags: 'The tags stay the same. Watch the syntax check change.',
    plain: 'Same tags. The parser extracted the object and left its syntax alone.',
    clean: 'The entire reply is one JSON object. No text was removed.',
    fenced: 'The JSON came from a Markdown code fence. Look for was_extracted in the report.',
    wrongType: 'Valid JSON. The tagger needs an array of strings. See the Python check below.',
    dupe: 'Which list should win? The parser rejects the duplicate before it can overwrite a value.',
    two: 'Either object could fit. The default policy refuses to choose between them.',
    truncated: 'The reply ends inside the array. Truncation repair is off by default.'
  };
  const errorMessage = code => ({
    duplicate_key: 'The same key appears twice.',
    ambiguous_candidates: 'More than one JSON candidate.',
    no_json_found: 'No JSON candidate found.',
    extraction_failed: 'Could not extract a complete value.',
    unsafe_integer: 'Integer outside the safe range.'
  })[code] || 'The parser refused the reply.';
  const show = (el, msg) => {
    el.hidden = !msg;
    el.textContent = msg || '';
  };
  const status = msg => show(byId('outcome'), msg);
  const local = byId('demo-notice');

  // Check both public files against the hashes in this page before enabling input.
  async function asset(name, digest) {
    const integrity = 'sha256-' + btoa(String.fromCharCode(...digest.match(/../g).map(s => parseInt(s, 16))));
    const res = await fetch(name + '?v=' + digest, {
      mode: 'same-origin',
      credentials: 'omit',
      integrity
    });
    if (!res.ok) throw new Error(name);
    return res;
  }
  const { wasm: artifact, cases: reference } = document.currentScript.dataset;
  const policy = optionsFor();
  const version = 'llmserde/0.1.0';
  const testVersion = 'llmserde-demo/1';
  let parse, cases, expected;
  try {
    const [module, data] = await Promise.all([
      asset('parser.wasm', artifact).then(r => r.arrayBuffer()).then(buf => WebAssembly.compile(buf)),
      asset('demo-data.json', reference).then(r => r.json())
    ]);
    parse = makeParser(module);
    ({ cases, expected } = data);
    if (!sameJSON(parse(initial, policy).envelope, JSON.parse(byId('full-json').textContent))) {
      throw new Error('Sample output changed');
    }
  } catch {
    show(local, 'Showing a recorded result. The interactive parser could not load. Reload the page to try again.');
    return;
  }

  let active;
  const setControls = disabled => {
    for (const id of ['save', 'replay', 'export']) byId(id).disabled = disabled;
  };
  // Indenting a nested result can make a valid test exceed the loader’s size limit.
  const serialize = current => JSON.stringify({
    format: testVersion,
    parser: version,
    wasm_sha256: artifact,
    raw: current.raw,
    options: policy,
    expected: current.envelope
  });

  function render(raw) {
    status('');
    show(local, '');
    byId('full').hidden = false;
    setControls(false);
    const sample = Object.keys(samples).find(k => samples[k] === raw) || 'custom';
    menu.value = sample;
    byId('try-title').textContent = ['review', 'finding', 'emptyReview'].includes(sample)
      ? reviewTitle : 'From model reply to JSON';
    const toggle = byId('compare');
    const comparison = comparisons[sample];
    toggle.parentElement.hidden = sample === 'custom';
    toggle.hidden = !comparison;
    if (comparison) toggle.textContent = comparison[0];
    byId('insight').textContent = explanations[sample] || '';
    try {
      const current = parse(raw, policy);
      active = { ...current, raw };
      const { report, status: decision, value, error } = current.envelope;
      const ok = decision === 'accepted';
      const ops = report.transformations.operations;
      const span = report.selection.input_span;
      byId('out-title').textContent = ok ? '02 / JSON for your app' : '02 / No value returned';
      byId('value').textContent = ok ? JSON.stringify(value) : error.code;
      const selected = span ? 'Selected UTF-8 bytes [' + span.join(', ') + ').' : 'Selection span unavailable.';
      const compareNative = sample === 'review' || sample === 'largeId';
      byId('summary').textContent = compareNative
        ? 'JSON.parse would return ' + JSON.stringify(JSON.parse(raw)) + '.'
        : ok ? selected : errorMessage(error.code);
      const verdict = byId('ruling');
      const accepted = report.disposition === 'recovered' ? 'Recovered' : 'Accepted by parser';
      verdict.textContent = ok ? accepted : 'Rejected at ' + error.stage;
      verdict.classList.toggle('refusal', !ok);
      const friendly = { extract_candidate: 'Extracted JSON', syntax_normalization: 'Normalized syntax' };
      const noOps = ops === null ? 'No transformation record.' : 'No transformations recorded.';
      byId('changes').textContent = ops?.length ? ops.map(o => friendly[o.code] || o.code).join(' · ') : noOps;
      const pretty = s => s.replaceAll('_', ' ');
      const { original_syntax: before, effective_syntax: after, schema } = report.checks;
      const syntax = 'Syntax ' + pretty(before) + (before === after ? '' : ' → ' + pretty(after));
      byId('syntax').textContent = syntax + ' · Schema ' + pretty(schema);
      byId('full-json').textContent = current.json;
    } catch (e) {
      active = null;
      toggle.parentElement.hidden = true;
      setControls(true);
      byId('full').hidden = true;
      for (const id of ['value', 'summary', 'ruling', 'changes', 'syntax', 'full-json']) byId(id).textContent = '';
      byId('out-title').textContent = '02 / No result';
      show(local, e.message);
    }
  }

  function select(raw) {
    box.value = raw;
    render(raw);
  }

  document.querySelector('.demo-local').textContent = 'LLMSerde 0.1.0 · Runs locally';
  box.readOnly = false;
  box.spellcheck = false;
  box.addEventListener('input', () => render(box.value));
  menu.onchange = () => {
    const custom = menu.value === 'custom';
    select(samples[menu.value]);
    if (custom) box.focus();
  };
  byId('compare').onclick = () => select(samples[comparisons[menu.value][1]]);
  byId('hint').textContent = 'Paste or edit a reply · 64 KiB limit';

  const download = (name, data) => {
    const link = document.createElement('a');
    const url = URL.createObjectURL(new Blob([data + '\n'], {
      type: 'application/json'
    }));
    link.href = url;
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  };
  byId('export').onclick = () => download('llmserde-result.json', active.json);
  byId('save').onclick = () => {
    download('llmserde-test.json', serialize(active));
    status('The test file includes the raw reply, options, parser identity and complete expected result.');
  };

  function replay(test, loaded) {
    if (test?.format !== testVersion || test.parser !== version || test.wasm_sha256 !== artifact
        || !sameJSON(test.options, policy) || typeof test.raw !== 'string' || !test.expected?.report) {
      throw new Error('Use a test saved with this demo, parser build and policy.');
    }
    const result = parse(test.raw, test.options);
    const matches = sameJSON(result.envelope, test.expected);
    if (loaded) select(test.raw);
    let detail = 'Match. The complete JSON result agrees with the saved test.';
    if (!matches) {
      const current = result.envelope,
        prior = test.expected;
      const sameValue = current.status === 'accepted' && prior.status === 'accepted' && sameJSON(current.value, prior.value);
      const checks = current.report.checks;
      const changed = Object.keys(checks).find(k => checks[k] !== prior.report?.checks?.[k]);
      detail = sameValue
        ? 'Mismatch. The JSON value is the same, but the report differs.'
        : 'Mismatch. The complete result differs from the saved test.';
      if (changed) detail += ' Check report.checks.' + changed + '.';
    }
    if (!loaded && matches) detail = 'Replay matched. The same text and policy produced the same complete JSON result.';
    status(detail);
  }
  byId('replay').onclick = () => {
    try {
      replay(JSON.parse(serialize(active)), false);
    } catch (e) {
      status(e.message);
    }
  };
  byId('load').onclick = () => byId('file').click();
  byId('file').onchange = async e => {
    const f = e.target.files[0];
    e.target.value = '';
    if (!f) return;
    try {
      if (f.size > 2 * 1024 * 1024) throw new Error('Please use a test file below 2 MiB.');
      replay(JSON.parse(await f.text()), true);
    } catch (e) {
      status(e instanceof SyntaxError ? 'The test file is not valid JSON.' : e.message);
    }
  };

  byId('suite').onclick = () => {
    const list = byId('results');
    list.replaceChildren();
    let passed = 0;
    for (const c of cases) {
      let ok = false;
      try {
        ok = sameJSON(parse(c.raw, optionsFor(c)).envelope, expected[c.id]);
      } catch {}
      const li = document.createElement('li');
      if (ok) passed++;
      li.textContent = (ok ? '✓ ' : '✕ ') + c.id;
      li.className = ok ? '' : 'refusal';
      list.append(li);
    }
    byId('checks').hidden = false;
    byId('checks').open = true;
    byId('check-summary').textContent = passed + ' / ' + cases.length + ' complete results match the reference';
    status('Conformance check finished. Each case used its own recorded policy.');
  };
  for (const selector of ['.demo-pick', '.demo-act', '#export']) document.querySelector(selector).hidden = false;
  select(initial);
})();
