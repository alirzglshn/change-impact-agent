import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from changes import apply

HERE = Path(__file__).resolve().parent
GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Market Benchmark",
    "GIT_AUTHOR_EMAIL": "benchmark@invalid",
    "GIT_AUTHOR_DATE": "2025-01-01T00:00:00+00:00",
    "GIT_COMMITTER_NAME": "Market Benchmark",
    "GIT_COMMITTER_EMAIL": "benchmark@invalid",
    "GIT_COMMITTER_DATE": "2025-01-01T00:00:00+00:00",
    "LC_ALL": "C",
}


def git(root: Path, *arguments: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), *arguments], env=GIT_ENV, text=True
    ).strip()


def generate(root: Path, cases: list[dict]) -> dict[str, str]:
    root.mkdir(parents=True)
    git(root, "init", "--object-format=sha1", "-b", "main", "--template=")
    git(root, "config", "core.filemode", "false")
    shutil.copytree(
        HERE / "sample", root, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__")
    )
    git(root, "add", "--", ".")
    git(root, "commit", "-m", "Release Market Orders")
    base = git(root, "rev-parse", "HEAD")
    result = {"base": base}
    for case in cases:
        scenario = case["id"]
        git(root, "switch", "--quiet", "-c", "scenarios/" + scenario, base)
        apply(root, scenario)
        git(root, "add", "--", ".")
        git(root, "commit", "-m", scenario)
        result[scenario] = git(root, "rev-parse", "HEAD")
    git(root, "switch", "--quiet", "main")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the known Git history independently of the expected verdicts."
    )
    parser.add_argument("destination", type=Path)
    opts = parser.parse_args()
    manifest = json.loads((HERE / "manifest.json").read_text())
    references = generate(opts.destination.resolve(), manifest["scenarios"])
    print(json.dumps(references, indent=2))


if __name__ == "__main__":
    main()
