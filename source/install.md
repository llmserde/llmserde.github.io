# Install LLMSerde

<p class="eyebrow">LLMSerde 0.1.0</p>

<p class="lede">Turn a reply like <code>Scores [8, 9,]</code> into <code>[8, 9]</code>. Try it locally without an API key, or <a href="#try-the-cli">see what changed in the CLI report</a>.</p>

## Quick start with npm {#nodejs-and-npm}

In a Node.js 24 project, install [LLMSerde](https://www.npmjs.com/package/llmserde/v/0.1.0)
with optional dependencies enabled.

[**Windows x64 requires a source build.**](getting-started.html#typescript-infer-from-runtime-validation) You can also [use the Python wheel](#python).

```{.bash data-copy="Node.js quick start"}
npm install --save-exact llmserde@0.1.0
node -p "require('llmserde').parseLlmJson('Scores [8, 9,]')"
```

You should see `[ 8, 9 ]`. LLMSerde finds the list and removes the trailing comma.
[Check the result with a TypeScript decoder](getting-started.html#typescript-infer-from-runtime-validation).

<details markdown="1">
<summary>Which Node.js builds are supported?</summary>

npm provides binaries for Linux x64 and ARM64 with glibc or musl,
macOS x64 and ARM64, and Windows ARM64. Check which Node.js build you run.

```{.bash data-copy="Node.js platform check"}
node -p "process.platform + ' ' + process.arch"
```

If you see `win32 x64`, you’re running x64 Node.js even if your machine is ARM64.
[Build the Node.js addon from source](getting-started.html#typescript-infer-from-runtime-validation).

</details>

## Python with pip {#python}

Use CPython 3.10 or later. In an empty directory on macOS or Linux,
create a virtual environment and install [LLMSerde from PyPI](https://pypi.org/project/llmserde/0.1.0/).

```{.bash data-copy="Python quick start on macOS or Linux"}
python3 -m venv .venv
. .venv/bin/activate
python -m pip install llmserde==0.1.0
python -c "import llmserde; print(llmserde.parse('Scores [8, 9,]'))"
```

<details markdown="1">
<summary>Windows x64 with PowerShell</summary>

Use the Python launcher to create the environment. These commands use its
interpreter directly, so you can leave your PowerShell execution policy as it is.

```{.powershell data-copy="Python quick start on Windows x64"}
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install llmserde==0.1.0
.\.venv\Scripts\python.exe -c "import llmserde; print(llmserde.parse('Scores [8, 9,]'))"
```

</details>

Both examples print `[8, 9]`. [Turn a reply into a Python dataclass](getting-started.html#python-compose-a-runtime-decoder)
or [check the available wheels](launch.html#package-verification-for-010).

## Rust on crates.io

To parse a reply into your own Serde struct, add the [typed parser](https://crates.io/crates/llmserde-typed/0.1.0)
in a Cargo project with Rust 1.88 or later.

```{.bash data-copy="Rust dependencies for typed parsing"}
cargo add 'llmserde-typed@=0.1.0'
cargo add serde --features derive
```

[Try the ticket triage example](use.html#run-the-triage-example) to see which replies your struct accepts.

<details markdown="1">
<summary>Just need a JSON value?</summary>

Use the [core parser](https://crates.io/crates/llmserde/0.1.0) on its own.

```{.bash data-copy="Rust core parser"}
cargo add 'llmserde@=0.1.0'
```

[Compare the Rust libraries](ecosystem.html).

</details>

## Debian and Ubuntu

Install the CLI on **amd64** with glibc 2.34 or later and `libgcc-s1`.
Choose APT for updates or download a standalone package for a one-time install.

### APT or aptitude

<details markdown="1">
<summary>1. Add the signed repository once</summary>

You’ll need curl, GnuPG and sudo. Compare the fingerprint with the one in
the [CLI repository](https://github.com/llmserde/llmserde-cli/blob/main/APT.md).
This block checks the downloads before installing the key and repository files.
The package preferences limit this source to `llmserde-cli`.

```{.bash data-copy="signed APT repository setup"}
(
  set -eu
  test "$(dpkg --print-architecture)" = amd64
  work=$(mktemp -d)
  trap 'rm -rf -- "$work"' EXIT
  cd "$work"
  base=https://llmserde.org/apt
  key=llmserde-archive-keyring.asc
  for file in "$key" llmserde.sources llmserde.pref; do
    curl -fsSL "$base/$file" -o "$file"
  done
  echo "5ff85fd51013ed5c14c68b88590bf4e9bd2f13b8ca5029710df52bdd812da9e1  $key" | sha256sum --check
  echo "096dd6cac91578cf0dc0b9d851d2fe68ec31ec7c4c010e22af8c4a631737d714  llmserde.sources" | sha256sum --check
  echo "5790f25c7452671093988c627edfb2f3752303773b251da87ad19d4d5e7b1bed  llmserde.pref" | sha256sum --check
  fp=$(gpg --homedir "$work" --batch --show-keys --with-colons "$key" |
    awk -F: '$1=="fpr"{print $10; exit}')
  test "$fp" = 7CAB0A1FF4AD260BB8D472A74A5F4654E562B554
  sudo install -d -m 0755 /etc/apt/keyrings
  sudo install -m 0644 "$key" "/etc/apt/keyrings/$key"
  sudo install -m 0644 llmserde.pref /etc/apt/preferences.d/llmserde.pref
  sudo install -m 0644 llmserde.sources /etc/apt/sources.list.d/llmserde.sources
  sudo apt update
)
```

[Repository details and removal instructions](https://llmserde.org/apt/).

</details>

**2. Install the CLI** after adding the repository.

```{.bash data-copy="APT installation"}
sudo apt install llmserde-cli
```

<details markdown="1">
<summary>Use aptitude instead</summary>

```{.bash data-copy="aptitude installation"}
sudo aptitude install llmserde-cli
```

</details>

### Standalone .deb

<details markdown="1">
<summary>Download, verify and install without changing APT sources</summary>

Start in an empty directory. The checksum must match before the installer runs.

```{.bash data-copy="standalone Debian package"}
base=https://github.com/llmserde/llmserde-cli/releases/download/v0.1.0
deb=llmserde-cli_0.1.0-1_amd64.deb
curl -fSL "$base/$deb" -o "$deb" &&
echo "fead71e4a155666fcceaf45d0c6bb75aedb41e13c04545fcbf35822bb84497db  $deb" | sha256sum --check &&
sudo apt install "./$deb"
```

</details>

## Try the CLI

Install the CLI through [APT](#debian-and-ubuntu) or Cargo, then run the example below.

<details markdown="1">
<summary>Install the CLI with Cargo</summary>

Build the [command-line tool](https://crates.io/crates/llmserde-cli/0.1.0)
with Rust 1.88 or later.

```{.bash data-copy="CLI installation with Cargo"}
cargo install --locked llmserde-cli --version 0.1.0
```

</details>

In a POSIX shell, ask for a report on the same reply.

```{.bash data-copy="CLI report example"}
llmserde-cli --version
printf '%s' 'Scores [8, 9,]' | llmserde-cli sanitize --report
```

Look for `"status": "accepted"` and the value `[8, 9]`.
The report records `extract_candidate` for finding the list and
`syntax_normalization` for removing the trailing comma.

[Read a report step by step](getting-started.html#inspect-a-cli-result)
or [compare accepted and rejected replies](examples.html).
