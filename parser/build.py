"""Rebuild or check the site parser without leaving Cargo output in the site."""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
WASM = ROOT.parent / "source" / "parser.wasm"
TOOLCHAIN = "+nightly-2026-09-06"
TARGET = "wasm32-unknown-unknown"


def compile_wasm(target_dir, offline):
    sysroot = subprocess.check_output(
        ["rustc", TOOLCHAIN, "--print", "sysroot"], text=True
    ).strip()
    cargo = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")).resolve()
    # Rust panic locations can embed machine-specific source paths even in
    # a stripped module. Use the same names on every maintainer's machine.
    paths = [(sysroot, "rust"), (cargo, "cargo"), (ROOT, "parser"), (target_dir, "target")]
    flags = [f"--remap-path-prefix={src}={dst}" for src, dst in paths]
    command = [
        "cargo", TOOLCHAIN, "build", "--release", "--locked", "--target", TARGET,
        "-Z", "build-std=std,panic_abort", "--target-dir", str(target_dir),
    ]
    if offline:
        command.append("--offline")
    env = dict(os.environ, CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags))
    subprocess.run(command, cwd=ROOT, env=env, check=True)
    data = (target_dir / TARGET / "release" / "llmserde_demo.wasm").read_bytes()
    if any(os.fsencode(src) in data for src, _ in paths):
        raise SystemExit("Local file path found in the generated module.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without writing")
    parser.add_argument("--offline", action="store_true", help="use cached dependencies only")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="llmserde-demo-") as tmp:
        data = compile_wasm(Path(tmp), args.offline)
    if args.check:
        if not WASM.is_file() or data != WASM.read_bytes():
            raise SystemExit("source/parser.wasm differs from the locked build.")
    else:
        WASM.write_bytes(data)
    print(f"{hashlib.sha256(data).hexdigest()}  source/parser.wasm")


if __name__ == "__main__":
    main()
