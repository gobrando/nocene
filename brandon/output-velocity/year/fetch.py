import subprocess, json, time, datetime, sys
OUT = open('commits.jsonl', 'a'); LOG = open('fetch.log', 'a')
def call(q, page):
    for attempt in range(6):
        r = subprocess.run(['gh', 'api', '-X', 'GET', 'search/commits', '-f', 'q=' + q, '-f', 'per_page=100', '-f', 'page=%d' % page, '-f', 'sort=author-date', '-f', 'order=asc'], capture_output=True, text=True)
        time.sleep(2.3)
        if r.returncode == 0:
            return json.loads(r.stdout)
        LOG.write('retry %s p%d: %s\n' % (q, page, r.stderr[:200])); LOG.flush(); time.sleep(20 * (attempt + 1))
    raise SystemExit('failed ' + q)
def span(a, b):
    q = 'user:gobrando -repo:gobrando/velocity -repo:gobrando/velocity-platform -repo:gobrando/friendly author-date:%s..%s' % (a.isoformat(), b.isoformat())
    d = call(q, 1); n = d['total_count']
    LOG.write('%s..%s total %d incomplete %s\n' % (a, b, n, d.get('incomplete_results'))); LOG.flush()
    if n > 1000 and b > a:
        mid = a + (b - a) // 2
        span(a, mid); span(mid + datetime.timedelta(days=1), b); return
    page = 1
    while True:
        for it in d['items']:
            c = it['commit']
            OUT.write(json.dumps(dict(r=it['repository']['name'], t=c['author']['date'], a=c['author']['name'], l=(it.get('author') or {}).get('login'), m=c['message'].split('\n')[0][:100], p=len(it.get('parents', [])), s=it['sha'][:10])) + '\n')
        OUT.flush()
        if page * 100 >= min(n, 1000) or not d['items']: break
        page += 1; d = call(q, page)
start = datetime.date(2025, 1, 1); end = datetime.date(2026, 12, 8)
a = start
while a <= end:
    b = min(end, (a.replace(day=1) + datetime.timedelta(days=32)).replace(day=1) - datetime.timedelta(days=1))
    span(a, b); a = b + datetime.timedelta(days=1)
LOG.write('DONE\n'); LOG.flush()
