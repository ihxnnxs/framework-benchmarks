#!/usr/bin/env python3
"""Score the best complete 10-second k6 window, using the upstream methodology."""
import collections
import datetime
import gzip
import json
import math
import pathlib
import sys

run = pathlib.Path(sys.argv[1])
duration = int(sys.argv[2])
profile = sys.argv[3] if len(sys.argv) > 3 else 'ramp'
start = datetime.datetime.fromisoformat((run / 'start-utc.txt').read_text().strip()).timestamp()
windows = collections.defaultdict(lambda: {'success': 0, 'failed': 0, 'checks_failed': 0, 'drops': 0, 'latency': []})
metrics = tuple(b'{"metric":"' + name + b'"' for name in (b'http_req_failed', b'http_req_duration', b'checks', b'dropped_iterations'))
with gzip.open(run / 'samples.json.gz', 'rb') as samples:
    for line in samples:
        if not line.startswith(metrics):
            continue
        point = json.loads(line)
        metric = point['metric']
        data = point['data']
        if metric != 'dropped_iterations' and data['tags'].get('phase') != 'load':
            continue
        window = math.floor((datetime.datetime.fromisoformat(data['time']).timestamp() - start) / 10)
        if not 0 <= window < duration // 10:
            continue
        bucket = windows[window]
        value = data['value']
        if metric == 'http_req_failed':
            bucket['failed' if value else 'success'] += 1
        elif metric == 'http_req_duration':
            bucket['latency'].append(value)
        elif metric == 'checks':
            bucket['checks_failed'] += not value
        else:
            bucket['drops'] += value

eligible = [(window, data) for window, data in windows.items()
            if data['latency'] and (profile == 'steady' or not data['failed'])]
if not eligible:
    print(json.dumps({'rps': 0, 'error': 'No complete failure-free window'}))
    sys.exit(0)
window, best = max(eligible, key=lambda pair: (pair[1]['success'], -pair[0]))
latency = sorted(best.pop('latency'))

def percentile(fraction):
    position = (len(latency) - 1) * fraction
    low, high = math.floor(position), math.ceil(position)
    return round(latency[low] + (position - low) * (latency[high] - latency[low]), 3)

print(json.dumps({'rps': best['success'] / 10, 'window_start_s': window * 10, **best,
                  'p50_ms': percentile(0.5), 'p95_ms': percentile(0.95), 'p99_ms': percentile(0.99)}))
