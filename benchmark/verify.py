"""Checks for Git history, source references, and oracle results."""

import json
import subprocess
import tempfile
from pathlib import Path

from generate import HERE, generate, git
from oracles import observes


def main() -> None:
    manifest = json.loads((HERE / "manifest.json").read_text())
    cases = manifest["scenarios"]
    ids = [case["id"] for case in cases]
    if len(ids) < 12 or len(ids) != len(set(ids)):
        raise AssertionError("Expected at least 12 distinct scenarios.")
    differences = []
    base_observations = {}
    with tempfile.TemporaryDirectory(prefix="market-benchmark-") as temp:
        workspace = Path(temp)
        source = workspace / "history"
        references = generate(source, cases)
        base = workspace / "base"
        git(source, "worktree", "add", "--quiet", "--detach", str(base), references["base"])
        for case in cases:
            scenario = case["id"]
            if case["base"] != references["base"] or case["candidate"] != references[scenario]:
                raise AssertionError(f"{scenario}: recorded commits differ from generated commits")
            if git(source, "rev-parse", case["candidate"] + "^") != case["base"]:
                raise AssertionError(f"{scenario}: candidate does not descend directly from base")
            pair = {"base": case["base"], "candidate": case["candidate"]}
            for reference in case["sources"]:
                blob = git(source, "show", pair[reference["revision"]] + ":" + reference["path"])
                line = blob.splitlines()[reference["line"] - 1]
                if reference["contains"] not in line:
                    raise AssertionError(f"{scenario}: unexpected source line {reference}")
            revision = workspace / scenario
            git(source, "worktree", "add", "--quiet", "--detach", str(revision), case["candidate"])
            oracle = case["oracle"]
            try:
                name = oracle["name"]
                if name not in base_observations:
                    base_observations[name] = observes(base, name)
                actual = (base_observations[name], observes(revision, name))
                expected = (oracle["base"], oracle["candidate"])
                if actual != expected:
                    differences.append(f"{scenario}: got {actual!r}, expected {expected!r}")
                else:
                    print(f"{scenario}: {actual[0]} -> {actual[1]}", flush=True)
            except subprocess.CalledProcessError as exc:
                differences.append(f"{scenario}: oracle process failed\n{exc.stdout}\n{exc.stderr}")
    if differences:
        raise SystemExit("\n".join(differences))
    print(f"Verified {len(cases)} Git revision pairs, source references, and differential oracles.")


if __name__ == "__main__":
    main()
