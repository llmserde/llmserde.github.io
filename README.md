# [LLMSerde.org](https://llmserde.org/)

LLMSerde parses untrusted LLM output into typed objects with an audit report.

[Try a reply in your browser](https://llmserde.org/#try) · [Install](https://llmserde.org/install.html) · [Acceptance contract](https://llmserde.org/contract.html) · [Core library](https://github.com/llmserde/llmserde)

Choose the command for your project.

```sh
cargo add 'llmserde-typed@=0.1.0'
python -m pip install llmserde==0.1.0
npm install --save-exact llmserde@0.1.0
```

A document tagger returns prose and a JSON object with a trailing comma.
Pass the original reply to the parser and check the decision before using the value.

```python
import json
import llmserde

reply = 'Suggested tags:\n{"tags":["rust","json"],}'
result = llmserde.parse_with_report(reply, capture_error_input=False)
if result["status"] == "accepted":
    print(json.dumps(result["value"]))
else:
    print(result["error"]["code"])
print(json.dumps(result["report"], indent=2))
```

The value is `{"tags":["rust","json"]}`. The report records both extraction
and syntax normalization. Your application still checks the shape of the tags
and decides what to do with them.

## Edit the website

GitHub Pages serves the root of `main` at [llmserde.org](https://llmserde.org/).
Everything committed here is public. Keep local test downloads, credentials,
browser dependencies and screenshots outside the repository.

- Edit the Markdown, styles, scripts and images in [source/](source/).
- [build.py](build.py) reads documentation, RFCs, licenses and acceptance cases
  from Git objects at the core revision in [SOURCE.json](SOURCE.json).
- [export.py](export.py) copies the verified build into the root. The HTML,
  root assets and [file hashes](build-manifest.json) are generated together.
- The [signed APT repository](https://llmserde.org/apt/) has a separate
  [source repository](https://github.com/llmserde/apt).

## Preview and test

Use Python 3.11 or later with Git and a sibling clone of
[llmserde/llmserde](https://github.com/llmserde/llmserde) at `../llmserde`.
Run these commands from this repository.

```sh
python3 -m venv ../.site-venv
. ../.site-venv/bin/activate
python -m pip install --require-hashes -r requirements.txt
core_sha=$(python -c 'import json; print(json.load(open("SOURCE.json"))["source_sha"])')
python build.py --core ../llmserde --core-sha "$core_sha"
python -m unittest discover tests
python -m http.server 8000 --bind 127.0.0.1 --directory _build
```

The tests read the core revision from `_build/SOURCE.json` after a build.
Without a preview they use the published `SOURCE.json`.

Open [the local demo](http://127.0.0.1:8000/#try) over HTTP so the browser
can fetch the parser and reference data. To check the layout, copy controls,
saved tests and parser in Chromium, make Playwright available to Node.js and
run the following commands. Set `CHROMIUM` to a system Chromium path if needed.

```sh
node tests/verify_home.cjs
node tests/verify_install_layout.cjs
```

With the Python package and CLI 0.1.0 installed, run
`python tests/verify_demo.py` to compare the examples with the recorded
[code review rejection](source/review-result.json) and
[tagger output](source/batch-example.json). The optional Rust checks in
[tests/](tests/) cover triage, schema projection and provider portability.
They use sibling source checkouts and cached Cargo dependencies.

## Browser parser

[The adapter](parser/src/lib.rs) compiles the released Rust crate to WebAssembly.
The page verifies the parser and reference data against the hashes in its HTML.
After loading, parsing, replay and the 18 reference comparisons run locally.
The recorded result stays readable if JavaScript or WebAssembly is unavailable.

The editor accepts up to 64 KiB of UTF-8 text. **Save test includes the raw
reply.** Loading a test compares the full result with the saved expectation
using the same parser build and options. The conformance cases use the
[core fixtures](https://github.com/llmserde/llmserde/tree/main/contract)
at the pinned revision and each case's own policy.

Normal site builds use the checked-in module. To verify it independently,
run the following commands. Omit `--check` to regenerate `source/parser.wasm`.
Add `--offline` to use cached dependencies.

```sh
rustup toolchain install nightly-2026-09-06 --profile minimal --component rust-src
python parser/build.py --check
```

## Publish

Commit reviewed sources first. From a clean tree, rebuild with the chosen
full core SHA, run the tests and then run `python export.py`. Review the diff
and commit the generated files separately. Push both commits together so
the source links on the deployed pages identify the exact revision.

Keep `CNAME`, `.nojekyll`, the crawler files and the public IndexNow key file
in the export. Check HTTPS, the homepage, installation guide and APT path
after deployment. See [GitHub Pages custom domains](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Credits and contact

Code and documentation are available under [MIT](LICENSE-MIT) or
[Apache-2.0](LICENSE-APACHE). See [dependency notices](parser/NOTICES.txt).
The shared [OpenRADIS](https://openradis.org/) stylesheet in [source/style.css](source/style.css)
is covered by the same license choice and pinned in [the design tests](tests/test_design.py).
The local GitHub and Substack paths come from
[Simple Icons 16.0.0](https://github.com/simple-icons/simple-icons/tree/16.0.0/icons)
under [CC0](https://github.com/simple-icons/simple-icons/blob/16.0.0/LICENSE.md).

[Contact the maintainers](https://llmserde.org/contact.html) ·
[hello@llmserde.org](mailto:hello@llmserde.org) ·
[security@llmserde.org](mailto:security@llmserde.org)
