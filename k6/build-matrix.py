#!/usr/bin/env python3
"""Group selected services that use identical Docker build configurations."""

import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def matrix(selection):
    registry = json.loads((ROOT / "benchmarks.json").read_text())
    variants = list(registry) if selection == "all" else selection.split(",") if selection else []
    if len(set(variants)) != len(variants) or not set(variants) <= registry.keys():
        raise ValueError("Select unique supported variants")
    config = json.loads(subprocess.check_output([
        "docker", "compose", "-f", "compose.yaml", "-f", "compose.ci.yaml",
        "--profile", "tools", "config", "--format", "json",
    ], cwd=ROOT, text=True))
    groups = {}
    for name in registry:
        service = config["services"][name]
        build = service["build"]
        if not set(build) <= {"context", "dockerfile", "args"}:
            raise ValueError(f"Unsupported build settings for {name}")
        key = json.dumps(build, sort_keys=True)
        group = groups.setdefault(key, {
            "name": name,
            "context": str(pathlib.Path(build["context"]).relative_to(ROOT)),
            "dockerfile": build.get("dockerfile", "Dockerfile"),
            "args": "\n".join(f"{k}={v}" for k, v in sorted(build.get("args", {}).items())),
            "tags": [],
        })
        if name in variants:
            group["tags"].append(service.get("image", f"{config['name']}-{name}"))
    selected = [group for group in groups.values() if group["tags"]]
    for group in selected:
        group["tags"] = "\n".join(group["tags"])
    return selected


if __name__ == "__main__":
    print(json.dumps(matrix(sys.argv[1])))
