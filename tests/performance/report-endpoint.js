import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 5 },
    { duration: '20s', target: 10 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    checks: ['rate==1'],
    http_req_duration: ['p(95)<1000'], // 95% of requests should be below 1s
    http_req_failed: ['rate<0.01'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const REPORT_ID = (__ENV.REPORT_ID || '').toLowerCase();
if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(REPORT_ID)) {
  throw new Error('Set REPORT_ID to the UUID of a completed report.');
}

export default function () {
  // Test report endpoint
  const res = http.get(`${BASE_URL}/api/reports/${REPORT_ID}`);
  
  check(res, {
    'report status is 200': (r) => r.status === 200,
    'response contains the requested completed report': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.id === REPORT_ID && body.status === 'done' && !!body.repo_url;
      } catch {
        return false;
      }
    },
  });
  
  sleep(1);
}
