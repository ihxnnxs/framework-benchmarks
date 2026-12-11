#!/usr/bin/env python3
"""Select changed benchmark implementations in a pull request."""

import argparse
import json
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHARED = {
    "benchmarks/run.py", "benchmarks/common.py", "benchmarks/zrk-workload.lua",
    "benchmarks/select-variants.py", "benchmarks/build-matrix.py",
    ".github/workflows/multicpu.yml",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def services(files):
    command = ["docker", "compose", "--project-directory", str(ROOT)]
    for file in files:
        command.extend(["-f", str(file)])
    command.extend(["config", "--format", "json"])
    return json.loads(subprocess.check_output(command, cwd=ROOT, text=True))["services"]


def select(base):
    registry = json.loads((ROOT / "benchmarks.json").read_text())
    changed = set(git("diff", "--name-only", "--no-renames", base, "HEAD").splitlines())
    if changed & SHARED:
        return list(registry)
    try:
        previous = json.loads(git("show", f"{base}:benchmarks.json"))
    except subprocess.CalledProcessError:
        return list(registry)

    affected = {
        name for name, entry in registry.items()
        if previous.get(name) != entry
        or any(path.startswith(prefix) for path in changed for prefix in entry["paths"])
    }
    if "compose.yaml" in changed:
        current_services = services([ROOT / "compose.yaml"])
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "compose.yaml"
            path.write_text(git("show", f"{base}:compose.yaml"))
            previous_services = services([path])
        for name, entry in registry.items():
            if any(current_services.get(service) != previous_services.get(service)
                   for service in (name, entry["database"])):
                affected.add(name)
    return [name for name in registry if name in affected]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    print(",".join(select(args.base)))
