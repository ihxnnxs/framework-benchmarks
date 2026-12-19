#!/usr/bin/env python3
"""Experimental 1/2 CPU scaling on a four-core runner with zrk."""
import argparse
import importlib.util
import json
import os
import pathlib
import resource
import statistics
import subprocess
import tempfile
import time
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('benchmark_ci', ROOT / 'k6/run-ci.py')
ci = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ci)
SPEC = importlib.util.spec_from_file_location('benchmark_labels', ROOT / 'k6/publish-results.py')
labels = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(labels)
RESULTS = ROOT / 'results/multicpu'


def measure(variant, port, cpus, phase, duration, directory, app, db, binary, paths):
    output = directory / f'{phase}.json'
    command = ['taskset', '-c', '3', binary, '-t1', '-c40', '-d', f'{duration}s',
               '--timeout', '5s', '--max-error-rate', '0', '--format', 'json',
               '-o', str(output), '--script', str(ROOT / 'k6/zrk-workload.lua'),
               '--header', f'Host: {variant}:8080']
    command += ['-R50'] if phase == 'latency' else ['--closed']
    command += [f'http://127.0.0.1:{port}', *paths]
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    app_start, db_start = ci.cpu_usec(app), ci.cpu_usec(db)
    started = time.monotonic()
    peak = ci.memory_mib(app)
    with (directory / f'{phase}.log').open('w') as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        while process.poll() is None:
            peak = max(peak, ci.memory_mib(app))
            time.sleep(0.25)
        if process.returncode:
            raise RuntimeError(f'zrk failed: {directory}/{phase}.log')
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    report = json.loads(output.read_text())
    elapsed = report['duration_s']
    client_cpu = (after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime) / elapsed * 100
    app_cpu, db_cpu = ci.cpu_usec(app) - app_start, ci.cpu_usec(db) - db_start
    p95 = next(line.split('=', 1)[1] for line in (directory / f'{phase}.log').read_text().splitlines()
               if line.startswith('p95_us='))
    result = dict(variant=variant, app_cpus=cpus, phase=phase, rps=report['achieved_rate'],
                  p95_ms=float(p95)/1000, p99_ms=report['latency_us']['p99']/1000,
                  app_cpu_ms_per_request=app_cpu/1000/report['requests'],
                  app_cpu_percent=app_cpu/1e6/elapsed*100, db_cpu_percent=db_cpu/1e6/elapsed*100,
                  generator_cpu_percent=client_cpu, peak_app_memory_mib=peak,
                  elapsed_wall_s=time.monotonic()-started, errors=report['errors'])
    result['valid'] = (report['requests'] > 0 and report['status_codes']['2xx'] == report['requests']
                       and not any(report['errors'].values())
                       and (phase != 'latency' or report['rate_ratio'] >= 0.98))
    result['generator_headroom'] = client_cpu < 85
    result['database_headroom'] = result['db_cpu_percent'] < 85
    print(json.dumps(result), flush=True)
    return result


def page_path(payload, key, variant, page):
    link = urllib.parse.urlsplit(payload[key])
    expected = f'/api/v1/chirps?page={page}'
    path = link.path + ('?' + link.query if link.query else '')
    if (link.netloc not in ('', f'{variant}:8080') or link.scheme not in ('', 'http')
            or link.fragment or path not in (expected, '/api/v1/chirps' if page == 1 else expected)):
        raise ValueError(f'Unexpected pagination link: {payload[key]}')
    return path


def latencies(value):
    """One or more comma-separated round trips in microseconds."""
    values = [int(part) for part in value.split(',')]
    if not values or len(set(values)) != len(values) or not all(0 <= v <= 5000 for v in values):
        raise argparse.ArgumentTypeError('expected unique microseconds, 0-5000, comma-separated')
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variants', default='symfony,symfony-dbal,webman-swoole,rust')
    parser.add_argument('--duration', type=int, default=60, choices=range(5, 601))
    parser.add_argument('--repeats', type=int, default=3, choices=range(1, 6))
    parser.add_argument('--zrk', default='zrk')
    parser.add_argument('--trial-offset', type=int, default=0, choices=range(5))
    parser.add_argument('--prebuilt', action='store_true')
    parser.add_argument('--summarize-dir', type=pathlib.Path)
    parser.add_argument('--db-latency-us', type=latencies, default=[0], metavar='US[,US...]',
                        help='Hold every database reply this long, as a network round trip in a data center would. '
                             'With several, each runner is measured at each in turn, on this machine')
    args = parser.parse_args()
    variants = args.variants.split(',') if args.variants != 'all' else list(ci.VARIANTS)
    if not variants or len(set(variants)) != len(variants) or not set(variants) <= ci.VARIANTS.keys():
        parser.error('Select unique benchmark variants')
    if args.summarize_dir:
        rows = [row for path in args.summarize_dir.rglob('trials.json') for row in json.loads(path.read_text())]
        write_report(rows, variants, args.repeats)
        return
    if not {0, 1, 2, 3} <= os.sched_getaffinity(0):
        parser.error('Need CPU IDs 0–3 available')
    os.environ.update(SWOOLE_WORKERS='4', SWOOLE_MODE='base', SWOOLE_JIT='tracing',
                      SWOOLE_JIT_BUFFER_SIZE='64M', LARAVEL_JIT='tracing', FRANKENPHP_WORKERS='4',
                      FRANKENPHP_MAX_REQUESTS='0', SWOOLE_MAX_REQUESTS='0', WEBMAN_MAX_REQUESTS='0',
                      TEMPEST_MAX_REQUESTS='0', BENCHMARK_PROJECTION='false')
    os.environ.setdefault('COMPOSE_PROJECT_NAME', 'chirper-multicpu')
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "environment.txt").write_text(ci.run("lscpu", capture_output=True).stdout + "\n" +
        ci.run("git", "rev-parse", "HEAD", capture_output=True).stdout + json.dumps(vars(args), indent=2) + "\n")
    rows = []
    with tempfile.TemporaryDirectory() as temporary:
        override = pathlib.Path(temporary) / 'resources.json'

        def use(latency, services):
            """Compose files and resources for one database latency; 0 leaves the databases as they are."""
            files = ['-f', str(ROOT / 'compose.yaml')]
            if latency:
                files += ['-f', str(ROOT / 'compose.latency.yaml')]
                # A database's proxy shares its CPU, as the network stack of a database server would.
                services = {**services, **{ci.VARIANTS[v][0] + '-latency': {'cpuset': '2'} for v in variants}}
            override.write_text(json.dumps({'services': services}))
            ci.COMPOSE = ['docker', 'compose', *files, '-f', str(override)]
            os.environ['DELAY_US'] = str(latency)

        use(max(args.db_latency_us), {})
        if not args.prebuilt:
            ci.compose("build", *variants)
        if any(args.db_latency_us):
            # One image serves every database's proxy.
            ci.compose('build', ci.VARIANTS[variants[0]][0] + '-latency')
        try:
            for trial in range(args.trial_offset, args.trial_offset + args.repeats):
                for cpus in (1, 2):
                    services = {}
                    for variant in variants:
                        db, _ = ci.VARIANTS[variant]
                        services[variant] = {'cpus': cpus, 'cpuset': '0' if cpus == 1 else '0,1'}
                        services[db] = {'cpus': 1, 'cpuset': '2'}
                    use(0, services)
                    resolved = json.loads(ci.compose('config', '--format', 'json', capture_output=True).stdout)['services']
                    for name, limits in services.items():
                        if any(resolved[name].get(key) != value for key, value in limits.items()):
                            raise RuntimeError(f'Incorrect CPU allocation for {name}')
                        if int(resolved[name]['mem_limit']) != 4 * 1024**3:
                            raise RuntimeError(f'Incorrect memory allocation for {name}')
                    order = variants[trial % len(variants):] + variants[:trial % len(variants)]
                    # Several latencies run back to back for each runner, first one way round, then the other.
                    pair = args.db_latency_us if trial % 2 == 0 else args.db_latency_us[::-1]
                    for variant in order:
                        for latency in pair:
                            use(latency, services)
                            db, port = ci.VARIANTS[variant]
                            suffix = f'-db-{latency}us' if len(args.db_latency_us) > 1 else ''
                            directory = RESULTS / f'{trial+1}-{cpus}cpu-{variant}{suffix}'
                            directory.mkdir(exist_ok=True)
                            try:
                                ci.compose('up', '-d', '--no-build', variant)
                                ci.wait_ready(variant, port)
                                ci.verify_contract(variant, port, directory)
                                _, _, first = ci.fetch(variant, port, '/api/v1/chirps')
                                _, _, second = ci.fetch(variant, port, '/api/v1/chirps?page=2')
                                paths = [page_path(json.loads(first), 'next_page_url', variant, 2),
                                         page_path(json.loads(second), 'prev_page_url', variant, 1)]
                                app, database = ci.container_cgroup(variant), ci.container_cgroup(db)
                                for phase, duration in [('warmup', 15), ('capacity', args.duration), ('latency', args.duration)]:
                                    row = measure(variant, port, cpus, phase, duration, directory, app, database, args.zrk, paths)
                                    if phase != 'warmup':
                                        row.update(trial=trial + 1, duration_seconds=duration, db_latency_us=latency)
                                        rows.append(row)
                                        (RESULTS / 'trials.json').write_text(json.dumps(rows, indent=2)+'\n')
                                    if not row['valid']:
                                        raise RuntimeError(f'Invalid {variant}/{phase}')
                            finally:
                                with (directory / 'containers.log').open('w') as log:
                                    logged = [variant, db] + ([db + '-latency'] if latency else [])
                                    subprocess.run(ci.COMPOSE + ['logs', '--no-color', *logged], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                                # The proxy goes too: running, it would still answer to the database's name.
                                ci.compose('stop', *logged)
        finally:
            use(max(args.db_latency_us), {})
            ci.compose('down')
    write_report(rows, variants, args.repeats)


def write_report(rows, variants, repeats):
    def trials(variant, cpus, phase, latency):
        selected = [r for r in rows if r['variant'] == variant and r['app_cpus'] == cpus and r['phase'] == phase
                    and r.get('db_latency_us', 0) == latency]
        if (len(selected) != repeats or not all(r['valid'] for r in selected)
                or len({r.get('trial', index) for index, r in enumerate(selected)}) != repeats):
            raise ValueError(f'Incomplete or invalid results for {variant}/{cpus}/{phase}/{latency} us')
        return selected

    def median(variant, cpus, phase, metric, latency):
        return statistics.median(r[metric] for r in trials(variant, cpus, phase, latency))

    def pair(variant, phase, metric, precision, latency):
        return ' / '.join(f'{median(variant, cpus, phase, metric, latency):.{precision}f}' for cpus in (1, 2))

    lines = ['All paired values are **1 vCPU / 2 vCPU**. Ranked by 1 vCPU throughput.', '']
    # Without database latency first, as before; then each latency's own tables.
    for latency in sorted({r.get('db_latency_us', 0) for r in rows}):
        if latency:
            lines.extend([f'Every database reply held {latency} µs, as a network round trip between servers in one '
                          'data center or availability zone.', ''])
        for category, title in ci.CATEGORIES.items():
            ordered = sorted((v for v in variants if ci.REGISTRY[v]['category'] == category),
                             key=lambda v: median(v, 1, 'capacity', 'rps', latency), reverse=True)
            if not ordered:
                continue
            lines.extend([f'### {title}{ci.latency_title(latency)}', '',
                          '| Framework/runtime | RPS | p95 (ms) | p99 (ms) | CPU/request (ms) | Peak RAM (MiB) | p95 at 50 RPS (ms) | zrk CPU % | DB CPU % |',
                          '|---|---:|---:|---:|---:|---:|---:|---:|---:|'])
            for variant in ordered:
                metrics = [pair(variant, 'capacity', metric, precision, latency) for metric, precision in
                           [('rps', 1), ('p95_ms', 2), ('p99_ms', 2), ('app_cpu_ms_per_request', 3), ('peak_app_memory_mib', 1)]]
                metrics.append(pair(variant, 'latency', 'p95_ms', 2, latency))
                metrics.extend(pair(variant, 'capacity', metric, 1, latency) for metric in ['generator_cpu_percent', 'db_cpu_percent'])
                limited = any(not r['generator_headroom'] or not r['database_headroom']
                              for cpus in (1, 2) for r in trials(variant, cpus, 'capacity', latency))
                name = labels.LABELS.get(variant, variant) + (' ⚠' if limited else '')
                lines.append('| ' + ' | '.join([name, *metrics]) + ' |')
            lines.append('')
    lines.append('⚠ Generator or database reached 85% average CPU in at least one capacity trial; scaling may be limited.')
    text = '\n'.join(lines) + '\n'
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / 'summary.md').write_text(text)
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            summary.write(text)


if __name__ == '__main__':
    main()
