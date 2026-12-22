"""Verify the forecast example offline using an existing npm install."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from verify_triage import ROOT, block


def arguments(client, revision, fixture):
    source = f"{revision}:recipes/mcp-host/fixtures/{fixture}.json"
    frames = json.loads(subprocess.check_output(["git", "-C", client, "show", source]))
    fragments = []
    for frame in frames:
        if frame.startswith("data: {"):
            delta = json.loads(frame.removeprefix("data: "))["choices"][0]["delta"]
            for call in delta.get("tool_calls", []):
                fragments.append(call["function"]["arguments"])
    return "".join(fragments)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node-project", type=Path, required=True)
    parser.add_argument("--client", type=Path)
    options = parser.parse_args()
    program = block("index.md", "javascript")
    result = subprocess.run(["node", "--input-type=module", "-e", program],
                            cwd=options.node_project, check=True, stdout=subprocess.PIPE, text=True)
    if result.stdout.splitlines() != ["Rome", "duplicate_key"]:
        raise SystemExit(f"Unexpected Node output: {result.stdout!r}")
    print(result.stdout, end="")

    if options.client:
        page = (ROOT / "source/index.md").read_text()
        revision = re.search(r"llmserde-client/tree/([0-9a-f]{40})/recipes/mcp-host", page)[1]
        for fixture, section in [
            ("case1_accepted", page.split("</figure>")[0]),
            ("case3_duplicate_key", program),
            ("case4_schema_violation", page.split("## From model arguments to an MCP tool call")[1]),
        ]:
            raw = arguments(options.client, revision, fixture)
            if not raw or raw not in section:
                raise SystemExit(f"Homepage differs from {fixture} at {revision}")
            print(fixture, raw)


if __name__ == "__main__":
    main()
