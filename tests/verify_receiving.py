"""Run the homepage's Python sample with the installed binding, offline."""
from importlib.metadata import version
import subprocess
import sys

from verify_triage import block


if __name__ == "__main__":
    program = block("index.md", "python")
    expected = block("index.md", "text")
    result = subprocess.run([sys.executable, "-c", program], check=True,
                            stdout=subprocess.PIPE, text=True)
    if result.stdout != expected + "\n":
        raise SystemExit(f"Homepage output differs with llmserde {version('llmserde')}: {result.stdout!r}")
    print(f"llmserde {version('llmserde')}")
    print(result.stdout, end="")
