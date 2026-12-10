import http from 'k6/http';
import { check } from 'k6';
const seconds = Number(__ENV.DURATION_SECONDS || 15);
const phase = __ENV.PROFILE;
const workload = phase === 'latency'
  ? { executor: 'constant-arrival-rate', rate: Number(__ENV.FIXED_RPS || 50), timeUnit: '1s', duration: `${seconds}s`, preAllocatedVUs: 25, maxVUs: 100 }
  : { executor: 'constant-vus', vus: 40, duration: `${seconds}s` };
export const options = {
  scenarios: { health: { ...workload, tags: { phase: 'load' }, gracefulStop: '5s' } },
  maxRedirects: 0,
  summaryTrendStats: ['avg', 'med', 'p(95)', 'p(99)', 'max'],
  thresholds: { 'http_reqs{phase:load}': ['count>0'], 'http_req_duration{phase:load}': ['p(99)>=0'], 'http_req_failed{phase:load}': ['rate>=0'], 'checks{phase:load}': ['rate>=0'] },
};
export default function () {
  const res = http.get(`${__ENV.BASE_URL}/up`, { headers: { Accept: 'application/json', 'Accept-Encoding': 'gzip' }, timeout: '5s' });
  check(res, { 'healthy HTTP response': r => r.status === 200 }, { phase: 'load' });
}
