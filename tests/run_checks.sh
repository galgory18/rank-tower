#!/bin/sh
# RANK TOWER — one-shot offline checks
#   sh tests/run_checks.sh
set -e
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}

echo "== 1) static link / SEO check =="
$PY tests/check_links.py

echo "== 2) mock GenRank API → refresh_snapshot.py =="
$PY tests/mock_api.py --port 8799 >/tmp/rt_mock.log 2>&1 &
MOCK=$!
sleep 1
GENRANK_API_KEY=local-test-key GENRANK_API_BASE=http://127.0.0.1:8799/api/v2 \
  $PY scripts/refresh_snapshot.py --lang ko --lang en --max-categories 4 --with-questions 2 --min-gap 0 --out /tmp/rt_snap_test.json
$PY - <<'EOF'
import json
s=json.load(open('/tmp/rt_snap_test.json'))
assert s['meta']['source']=='genrank-api-v2', s['meta']
for l in ('ko','en'):
    L=s['langs'][l]; assert len(L['order'])>=3 and L['week'], (l, L.get('week'))
    c=L['categories'][L['order'][0]]; assert len(c['rankings'])==10 and c['rankings'][0]['href'].startswith('/'+L['locale']+'/e/')
    assert c['questions'] is not None
print('refresh_snapshot.py OK:', {l: len(s['langs'][l]['order']) for l in ('ko','en')}, 'calls', s['meta']['api_calls'])
EOF

echo "== 3) dev_server live proxy mode (mock API) =="
rm -rf data/cache
GENRANK_API_KEY=local-test-key GENRANK_API_BASE=http://127.0.0.1:8799/api/v2 RT_MAX_CATEGORIES=4 RT_MIN_GAP=0 \
  $PY scripts/dev_server.py --port 8767 >/tmp/rt_dev_live.log 2>&1 &
DEV=$!
sleep 1.2
curl -s "http://127.0.0.1:8767/api/genrank/health"; echo
curl -s "http://127.0.0.1:8767/api/genrank/snapshot?language=ko" > /tmp/rt_live_snap.json
$PY - <<'EOF'
import json
d=json.load(open('/tmp/rt_live_snap.json'))
assert d['meta']['source']=='genrank-api-v2', d['meta']
L=d['langs']['ko']; assert len(L['categories'])==4 and L['week']=='2026-52'
print('dev_server live proxy OK:', len(L['categories']), 'categories, week', L['week'])
EOF
curl -s "http://127.0.0.1:8767/" | grep -c 'data-proxy="1"' >/dev/null && echo "dev_server injects data-proxy=1 OK"
kill $DEV 2>/dev/null || true
kill $MOCK 2>/dev/null || true
rm -rf data/cache
echo "all checks passed"
