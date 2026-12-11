#!/usr/bin/env python3
"""Shared benchmark resource and HTTP contract validation."""

import gzip
import json
import pathlib
import subprocess
import time
import urllib.error
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "-f", "compose.yaml"]
REGISTRY = json.loads((ROOT / "benchmarks.json").read_text())
VARIANTS = {name: (entry["database"], entry["port"]) for name, entry in REGISTRY.items()}
CATEGORIES = {"orm": "ORM", "raw": "Raw SQL / Query Builder"}


def run(*args, **kwargs):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, **kwargs)


def compose(*args, **kwargs):
    return run(*COMPOSE, *args, **kwargs)


def container_cgroup(service):
    container = compose("ps", "-q", service, capture_output=True).stdout.strip()
    pid = run("docker", "inspect", "--format", "{{.State.Pid}}", container,
              capture_output=True).stdout.strip()
    return cgroup_for_pid(pid)


def cgroup_for_pid(pid):
    for line in pathlib.Path(f"/proc/{pid}/cgroup").read_text().splitlines():
        if line.startswith("0::"):
            return pathlib.Path("/sys/fs/cgroup") / line[3:].lstrip("/")
    raise RuntimeError("The suite requires cgroup v2")


def cpu_usec(cgroup):
    return int(dict(line.split() for line in (cgroup / "cpu.stat").read_text().splitlines())["usage_usec"])


def memory_mib(cgroup):
    return int((cgroup / "memory.current").read_text()) / 1024**2


def validate_resources(variants, services, cpus):
    def check(service, cpus, cpuset, memory):
        config = services[service]
        if (float(config.get("cpus", 0)) != cpus
                or config.get("cpuset") != cpuset
                or int(config.get("mem_limit", 0)) != memory * 1024**3):
            raise ValueError(f"{service}: CPU or memory limits do not match the benchmark contract")

    for variant in variants:
        if REGISTRY[variant].get("category") not in CATEGORIES:
            raise ValueError(f"{variant}: declare an ORM or Raw SQL category")
        database, port = VARIANTS[variant]
        check(variant, cpus, "0" if cpus == 1 else "0,1", 4)
        check(database, 1, "2", 4)
        config = services[variant]
        if set(config.get("depends_on", {})) != {database}:
            raise ValueError(f"{variant}: expected one dedicated database dependency")
        if not any(p.get("host_ip") == "127.0.0.1" and int(p["published"]) == port
                   and p["target"] == 8080 for p in config.get("ports", [])):
            raise ValueError(f"{variant}: incorrect benchmark port")


def fetch(variant, port, path):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers={
        "Host": f"{variant}:8080", "Accept": "application/json", "Accept-Encoding": "gzip",
    })
    try:
        response = urllib.request.urlopen(request, timeout=5)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = response.read()
        if response.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
        return response.status, response.headers, body


def wait_ready(variant, port):
    deadline = time.monotonic() + 120
    error = None
    while time.monotonic() < deadline:
        try:
            status, _, _ = fetch(variant, port, "/up")
            if status == 200:
                return
            error = f"HTTP {status}"
        except (OSError, ValueError) as exception:
            error = str(exception)
        time.sleep(2)
    raise RuntimeError(f"{variant} on port {port} did not become ready: {error}")


def verify_contract(variant, port, directory):
    def get(path):
        status, headers, body = fetch(variant, port, path)
        if status != 200 or headers.get("Content-Encoding") != "gzip":
            raise ValueError(
                f"{path}: expected HTTP 200 and gzip, got {status}, "
                f"encoding={headers.get('Content-Encoding')}, body={body[:300]!r}"
            )
        vary = ",".join(headers.get_all("Vary", [])).lower().split(",")
        if "accept-encoding" not in {value.strip() for value in vary}:
            raise ValueError(f"{path}: missing Vary: Accept-Encoding")
        if not headers.get("Content-Type", "").lower().startswith("application/json"):
            raise ValueError(f"{path}: expected JSON")
        return json.loads(body)

    def verify_chirp(chirp, identifier, text=None, username=None):
        author = (identifier - 1) % 10 + 1
        if (chirp["id"], chirp["text"], chirp["author"]["id"], chirp["author"]["username"]) != (
            identifier, text if text is not None else f"Chirp {identifier}",
            author, username if username is not None else f"author{author}",
        ):
            raise ValueError(f"Unexpected chirp data for ID {identifier}")

    for page in range(1, 5):
        body = get(f"/api/v1/chirps?page={page}")
        rows = body.get("data", body.get("results"))
        if not isinstance(rows, list) or len(rows) != 50:
            raise ValueError(f"Page {page} must contain exactly 50 chirps")
        for index, chirp in enumerate(rows):
            verify_chirp(chirp, 200 - (page - 1) * 50 - index)
    for identifier in range(1, 201):
        verify_chirp(get(f"/api/v1/chirps/{identifier}"), identifier)

    # A response based on cached or hardcoded seed data must fail even if the
    # initial fixture matches. Restore the dedicated database before measuring.
    database, _ = VARIANTS[variant]
    def sql(statement):
        compose("exec", "-T", database, "mysql", "-ubenchmark", "-pbenchmark",
                "benchmark", "-e", statement, capture_output=True)

    def verify_latest(text=None, username=None):
        verify_chirp(get("/api/v1/chirps/200"), 200, text, username)
        feed = get("/api/v1/chirps")
        verify_chirp(feed.get("data", feed.get("results"))[0], 200, text, username)

    try:
        sql("UPDATE chirps SET text='Chirp 200 verification' WHERE id=200; "
            "UPDATE authors SET username='author10 verification' WHERE id=10;")
        verify_latest("Chirp 200 verification", "author10 verification")
    finally:
        sql("UPDATE chirps SET text='Chirp 200' WHERE id=200; "
            "UPDATE authors SET username='author10' WHERE id=10;")
    verify_latest()
    (directory / "contract.json").write_text(json.dumps({
        "variant": variant, "pages": 4, "details": 200, "fresh_database_reads": True, "valid": True,
    }, indent=2) + "\n")
