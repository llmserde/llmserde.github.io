"""Run the homepage and install examples against the installed CLI and Python package."""

import argparse
import html
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

import llmserde

from verify_triage import ROOT, block


def run_json(args, **kwargs):
    output = subprocess.check_output(args, **kwargs)
    return json.loads(output)


def check(name, actual, expected):
    if actual != expected:
        raise SystemExit(f"{name} differs from the recorded example")
    print(f"{name} matches")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="llmserde-cli")
    args = parser.parse_args()
    cli = shutil.which(args.cli)
    if not cli:
        parser.error("Install llmserde-cli or supply its path with --cli")
    cli = str(Path(cli).resolve())
    record = json.loads(block("index.md", "json"))
    example = json.loads((ROOT / "source/batch-example.json").read_bytes())
    home = (ROOT / "source/index.md").read_text()
    raw = re.search(r'<textarea id="raw"[^>]*>(.*?)</textarea>', home, re.S)[1]
    review = html.unescape(raw)
    check("Standard JSON decode", json.loads(review), {"items": []})
    rejected = subprocess.run([cli, "sanitize", "--report"], input=review.encode(), capture_output=True)
    check("Review exit code", rejected.returncode, 1)
    expected = json.loads((ROOT / "source/review-result.json").read_bytes())
    check("Review CLI rejection", json.loads(rejected.stdout), expected)
    check("Review Python rejection", llmserde.parse_with_report(review), expected)

    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "replies.jsonl").write_text(block("index.md", "json") + "\n")
        command = shlex.split(block("index.md", "bash"))
        check("Batch command", command, ["llmserde-cli", "batch", "--file", "replies.jsonl"])
        check("CLI batch output", run_json([cli, *command[1:]], cwd=work), example)
    install = (ROOT / "source/install.md").read_text()
    line = next(line for line in install.splitlines() if "| llmserde-cli sanitize --report" in line)
    reply = subprocess.check_output(shlex.split(line.split("|", 1)[0]))
    check("Install example input", reply.decode(), record["text"])
    check("CLI report", run_json([cli, "sanitize", "--report"], input=reply), example["result"])
    code = block("index.md", "python") + "\nimport json\nprint(json.dumps([reply, result]))"
    reply, result = run_json([sys.executable, "-c", code])
    check("Python input", reply, record["text"])
    check("Decoded tags", result["value"], example["result"]["value"]["tags"])
    check("Application type check", result["report"]["checks"]["application_type"], "passed")
    check("Schema check", result["report"]["checks"]["schema"], "not_run")
    check("Parser operations", result["report"]["transformations"], example["result"]["report"]["transformations"])


if __name__ == "__main__":
    main()
