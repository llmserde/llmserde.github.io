# Install LLMSerde

<p class="eyebrow">Version 0.1.0</p>

For a quick test, install the CLI with Cargo or APT and [try one reply](#try-the-cli).
You can run it offline without a model account.

## Rust on crates.io

With Rust 1.88 or later, add the [typed parser](https://crates.io/crates/llmserde-typed/0.1.0)
to a Cargo project to parse directly into a Serde struct.

```bash
cargo add 'llmserde-typed@=0.1.0'
cargo add serde --features derive
```

For the [core parser](https://crates.io/crates/llmserde/0.1.0) alone, run
`cargo add 'llmserde@=0.1.0'`. [Run the Rust example](use.html#run-the-triage-example)
or [compare the libraries](ecosystem.html).

To install the [command-line tool](https://crates.io/crates/llmserde-cli/0.1.0) on its own, run

```bash
cargo install --locked llmserde-cli --version 0.1.0
```

## Debian and Ubuntu

The CLI package supports **amd64** with glibc 2.34 or later and libgcc-s1.
Choose one installation method.

### APT or aptitude

First [verify the key and add the signed repository](https://llmserde.org/apt/).
Then install the CLI by name to receive updates through your package manager.

```bash
sudo apt update
sudo apt install llmserde-cli
```

With aptitude, use `sudo aptitude install llmserde-cli` for the second command.

### Standalone .deb

For a one-time installation, download the release and check its SHA-256
before installing. This leaves your APT sources unchanged.

```bash
base=https://github.com/llmserde/llmserde-cli/releases/download/v0.1.0
deb=llmserde-cli_0.1.0-1_amd64.deb
curl -fSL "$base/$deb" -o "$deb" &&
echo "fead71e4a155666fcceaf45d0c6bb75aedb41e13c04545fcbf35822bb84497db  $deb" | sha256sum --check &&
sudo apt install "./$deb"
```

## Try the CLI

```bash
llmserde-cli --version
printf '%s' '{"ok": true,}' | llmserde-cli sanitize --report
```

The report should show an accepted value of `{"ok":true}` and
`syntax_normalization` for the trailing comma. [Read the full report](getting-started.html#inspect-a-cli-result).

## Node.js and npm

**The main npm package is pending.** The signed archive passed its [installation checks](launch.html#package-verification-for-010).
The seven npm targets are Linux x64 and ARM64 with glibc or musl, macOS x64 and ARM64, and Windows ARM64.

**Windows x64 requires a source build.** This includes x64 Node on Windows ARM64.
Check your Node architecture with `node -p "process.arch"`.
[Build the Node.js addon from source](getting-started.html#typescript-infer-from-runtime-validation) while publication is pending.

Use the following commands in a Node 24 project only after the
[release record](launch.html#package-verification-for-010) confirms npm publication. Keep optional dependencies
enabled so npm can install the native binary for your platform.

```bash
npm install --save-exact llmserde@0.1.0
node -e "console.log(require('llmserde').parseLlmJson('42'))"
```

The check prints `42`. For a report, import `parseWithReport` from
`llmserde/report.js`.

## Python

Install [llmserde 0.1.0 from PyPI](https://pypi.org/project/llmserde/0.1.0/) with CPython 3.10 or newer.
In a fresh directory, use a POSIX shell to create a virtual environment and try one reply.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install llmserde==0.1.0
python -c 'import llmserde; print(llmserde.parse("Draft {\"ok\": true,}"))'
```

The example prints `{'ok': True}` without calling a model.
[Try the dataclass example or see the Windows instructions](getting-started.html#python-compose-a-runtime-decoder).
The [release record](launch.html#package-verification-for-010) lists wheel platforms and installation checks.
