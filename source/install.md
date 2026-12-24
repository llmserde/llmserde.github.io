# Install LLMSerde

<p class="eyebrow">LLMSerde 0.1.0</p>

<p class="lede">Use <code>llmserde-cli</code> to inspect a model reply, or add LLMSerde to a <a href="#nodejs-and-npm">Node.js</a>, <a href="#rust-on-cratesio">Rust</a> or <a href="#python">Python</a> project.</p>

Install the CLI on [Debian or Ubuntu](#debian-and-ubuntu) or [build it with Cargo](#rust-on-cratesio).

## Quick start with npm {#nodejs-and-npm}

Add [LLMSerde](https://www.npmjs.com/package/llmserde/v/0.1.0) to a Node.js 24 project.

```{.bash data-copy="Node.js quick start"}
npm install --save-exact llmserde@0.1.0
```

<details markdown="1">
<summary>Supported platforms and source builds</summary>

Keep optional dependencies enabled so npm can install the native binary.
Check which Node.js build you’re using.

```{.bash data-copy="Node.js platform check"}
node -p "process.platform + ' ' + process.arch"
```

[Check the platform list and build from source](getting-started.html#typescript-infer-from-runtime-validation).

</details>

## Debian and Ubuntu

### APT or aptitude

The amd64 package requires glibc 2.34 or later and `libgcc-s1`.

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

**2. Install the CLI**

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

The standalone amd64 package leaves your APT sources unchanged.

<details markdown="1">
<summary>Download, verify and install</summary>

Start in an empty directory. The checksum must match before the installer runs.

```{.bash data-copy="standalone Debian package"}
base=https://github.com/llmserde/llmserde-cli/releases/download/v0.1.0
deb=llmserde-cli_0.1.0-1_amd64.deb
curl -fSL "$base/$deb" -o "$deb" &&
echo "fead71e4a155666fcceaf45d0c6bb75aedb41e13c04545fcbf35822bb84497db  $deb" | sha256sum --check &&
sudo apt install "./$deb"
```

</details>

## Rust on crates.io

Build [the CLI](https://crates.io/crates/llmserde-cli/0.1.0) with Rust 1.88 or later.

```{.bash data-copy="CLI installation with Cargo"}
cargo install --locked llmserde-cli --version 0.1.0
```

### Rust libraries

Use [`llmserde-typed`](https://crates.io/crates/llmserde-typed/0.1.0) to parse replies into Serde structs.

```{.bash data-copy="Rust dependencies for typed parsing"}
cargo add 'llmserde-typed@=0.1.0'
cargo add serde --features derive
```

<details markdown="1">
<summary>Install just the core parser</summary>

Use [`llmserde`](https://crates.io/crates/llmserde/0.1.0) for JSON values.

```{.bash data-copy="Rust core parser"}
cargo add 'llmserde@=0.1.0'
```

</details>

## Python

Install [LLMSerde from PyPI](https://pypi.org/project/llmserde/0.1.0/) in a
[virtual environment](getting-started.html#python-compose-a-runtime-decoder) with CPython 3.10 or later.

```{.bash data-copy="Python installation"}
python -m pip install llmserde==0.1.0
```

## Try the CLI

Check your version and list the available commands.

```{.bash data-copy="CLI commands"}
llmserde-cli --version
llmserde-cli --help
```

## Run the local demo {#demo}

Parse the [tagger example](./#from-model-reply-to-application-code) and inspect the JSON result and its audit report.

```{.bash data-copy="CLI report example"}
printf '%s\n%s' 'Suggested tags:' '{"tags":["rust","json"],}' | llmserde-cli sanitize --report
```

The result contains `{"tags":["rust","json"]}`. The report records extraction and syntax normalization.

[Read the report step by step →](getting-started.html#inspect-a-cli-result)

<nav class="next-steps" aria-label="Continue reading">
<a href="use.html#run-the-triage-example"><span>Use your own types</span>Run the triage example →</a>
<a href="examples.html"><span>Inspect model replies</span>Compare accepted and rejected replies →</a>
</nav>
