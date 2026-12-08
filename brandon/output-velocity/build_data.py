"""Build the Output Velocity page.

Usage: python3 build_data.py [workdir]
workdir (default: this file's folder) must hold the inputs refresh.sh writes:
  commits.txt, commits-friendly.txt   git log --no-merges --format='@@%H|%aI|%an|%s' --numstat
  prs-velocity.jsonl, prs-friendly.jsonl   one pull request per line: n, t, c, m, x, d
  sessions.jsonl   one Claude session per line: c (created, UTC), o (origin), p (1 if an agent opened it), f (1 if Friendly)
  template.html    the page, with /*DATA*/ where the dataset goes
It writes data.json and out/index.html. Change START and END below to move the window.
"""
import re, json, collections, datetime, os, statistics, sys

S = (sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))).rstrip('/') + '/'
from zoneinfo import ZoneInfo
CHI = ZoneInfo('America/Chicago'); UTC = datetime.timezone.utc
# Every time in the dataset is Central wall-clock time stored as if it were UTC, so the page needs no time-zone maths.
def wall(y, m, d):
    return datetime.datetime(y, m, d, tzinfo=UTC).timestamp()
START = wall(2026, 9, 1)
END = wall(2026, 12, 8)
LEVERAGE_FROM = wall(2026, 12, 3)  # first day the session list is dense
EXCL = 0


def ep(s):
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(CHI).replace(tzinfo=UTC).timestamp()


def load(p):
    global EXCL
    commits = []; cur = None
    for l in open(p, errors='replace'):
        l = l.rstrip('\n')
        if l.startswith('@@'):
            h, t, a, s = l[2:].split('|', 3); cur = dict(h=h, t=ep(t), a=a, s=s, f=[]); commits.append(cur)
        elif l.strip():
            a = l.split('\t')
            if len(a) >= 3:
                cur['f'].append((0 if a[0] == '-' else int(a[0]), 0 if a[1] == '-' else int(a[1]), a[2]))
    EXCL += sum(1 for c in commits if len(c['f']) > 1000 and START <= c['t'] < END)
    return [c for c in commits if 0 < len(c['f']) <= 1000 and START <= c['t'] < END]


# (id, name, kind of work, regex) — the first rule that matches the normalised file path wins.
# Kinds: surface = product features, commerce = channels and integrations, engine = engine room,
# quality = quality and shipping, records = docs and records.
V = [
 ('ios', 'iOS app', 'surface', r'^ios/'),
 ('studio', 'Creative Studio', 'surface', r'creative|studio|canvas|image|picture|photo|video'),
 ('ask', 'Ask Baryn', 'surface', r'\basks?\b'),
 ('landing', 'Landing page & public site', 'surface', r'landing|nocene|\bsite\b|/start/|partners?\b|register'),
 ('meta', 'Meta ads & social posts', 'commerce', r'\bmeta\b|instagram|facebook|social'),
 ('amzads', 'Amazon Ads', 'commerce', r'amazon-ads|\bads\b|search-terms|budget|\bbids?\b|keyword|campaign'),
 ('shopprod', 'Shopify products, pages & menus', 'commerce', r'shopify-product|collection|shopify-page|\bmenu|shopify-theme'),
 ('discount', 'Shopify discount codes', 'commerce', r'discount'),
 ('amzlist', 'Amazon listings & prices', 'commerce', r'listing|\btitle\b|\bprices?\b'),
 ('amz', 'Amazon account & data', 'commerce', r'amazon|sp-api|\bfba\b'),
 ('orders', 'Orders, stock & returns', 'commerce', r'\borders?\b|stock|inventory|returns?\b'),
 ('shopify', 'Shopify connection & reads', 'commerce', r'shopify'),
 ('email', 'Email & buyer messaging', 'commerce', r'messaging|email|review-request|abandoned|\bsends?\b|buyers?\b'),
 ('mission', 'Missions, plans & receipts', 'engine', r'mission|receipt|\bplans?\b|flight'),
 ('approve', 'Approvals, undo & safety switches', 'engine', r'approval|safety|switch|fuses?\b|authority|grant|broker|policy|\blift\b|\bundo|revert'),
 ('action', 'Action engine', 'engine', r'executor|action|operation|proposal|filing|\bact\b|\bwrite'),
 ('connect', 'Connections & credentials', 'engine', r'credential|connect|oauth|\btls\b|token'),
 ('account', 'Sign-in, accounts & billing', 'surface', r'signin|sign-in|sign-out|account|billing|subscription|members?\b|renewal|\baccess\b|\bauth'),
 ('evals', 'Evals & learning from asks', 'quality', r'\bevals?\b|learning|replay|\btraces?\b|judg'),
 ('security', 'Security & compliance', 'quality', r'security|vulnerab|audit|privacy|legal|purge|rotat|encrypt|redact|cross-spawn'),
 ('rescue', 'Backlog rescue', 'quality', r'rescue|backlog'),
 ('ci', 'Release trains & CI', 'quality', r'^\.github|\bci\b|\btrains?\b|deploy|release|\bgate|reachab|baseline|eslint|typecheck|package(-lock)?\.json|vercel'),
 ('db', 'Database & storage', 'engine', r'postgres|\bsql\b|storage|\bstore\b|migration|database'),
 ('jobs', 'Jobs, runners & workers', 'engine', r'\bjobs?\b|runner|worker|runtime|schedul|clock|cron|harness'),
 ('tools', 'Tool host & playbooks', 'engine', r'tool-host|playbook|\bpacks?\b|\bmcp\b|\btools?\b'),
 ('reads', 'Business reads & evidence', 'engine', r'hosted-read|\breads?\b|readings|snapshot|observation|evidence|source-records'),
 ('catalog', 'Catalog & products', 'commerce', r'catalog|product|checkup'),
 ('cards', 'Activity feed & change cards', 'surface', r'activity|\bfeed\b|\bcards?\b'),
 ('workspace', 'Workspace & Knowledge', 'surface', r'knowledge|workspace|dashboard'),
 ('onboard', 'Onboarding & first-day audit', 'surface', r'first-day|onboard|first-read|\bsetup\b'),
 ('screens', 'App screens & routing', 'surface', r'design|screen|layout|\.css$|components?/|\bpage\b|routing|\broutes?\b|mobile|settings|sidebar'),
 ('docs', 'Docs, handoffs & reports', 'records', r'^docs/|\.md$'),
 ('scripts', 'Scripts & tooling', 'quality', r'^scripts/'),
 ('state', 'Operating records', 'records', r'^state/|^worklog/|^tenants/|^skills/'),
 ('tests', 'Tests (general)', 'quality', r'^tests/|^app/tests'),
 ('lib', 'Core library (general)', 'engine', r'^lib/|^app/src/lib'),
 ('other', 'Everything else', 'records', r'.'),
]
F = [
 ('f-plaid', 'Plaid & bank sync', 'commerce', r'plaid|bank'),
 ('f-money', 'Money & forecast', 'surface', r'forecast|money|allocation|future|recurring|payment'),
 ('f-notify', 'Notifications & delivery', 'surface', r'notification|delivery|\bpush\b|vapid|email'),
 ('f-food', 'Food & meals', 'surface', r'\bmeals?\b|food'),
 ('f-places', 'Places', 'surface', r'\bplaces?\b'),
 ('f-people', 'People', 'surface', r'people|composer'),
 ('f-claims', 'Claims', 'surface', r'claims'),
 ('f-assist', 'Assistant & subscriptions', 'surface', r'assistant|\bmcp\b|subscription|usage'),
 ('f-native', 'Native app foundation', 'surface', r'native|\bios\b|import-guard'),
 ('f-life', 'Data lifecycle, backup & recovery', 'engine', r'lifecycle|backup|recovery|rollback|drill|attest|evidence'),
 ('f-db', 'Database & migrations', 'engine', r'migration|postgres|database|\bdb\b|packages/db'),
 ('f-jobs', 'Jobs & scheduler', 'engine', r'\bjobs?\b|scheduler|runner|driver'),
 ('f-house', 'Household, Today & planning', 'surface', r'household|navigation|today|\blife\b|planning|\bplans?\b|follow'),
 ('f-gates', 'Gates, CI & releases', 'quality', r'\bgate|workflow|validation|\bci\b|release|acceptance|^\.github'),
 ('f-docs', 'Status log, specs & docs', 'records', r'status\.md|^docs/|\.md$'),
 ('f-web', 'Web app screens', 'surface', r'design|screen|component|\bpage\b|apps/web'),
 ('f-other', 'Everything else', 'records', r'.'),
]


def norm(p):
    return re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', p).lower().replace('_', '-')


def classify(rules, path):
    p = norm(path)
    # The business's own record (state, worklog, tenant data) is a record whatever its file is called.
    if rules is V and re.match(r'(state|worklog|tenants)/', p):
        return next(i for i, r in enumerate(rules) if r[0] == 'state')
    for i, r in enumerate(rules):
        if re.search(r[3], p):
            return i
    return len(rules) - 1


lanes = []; events = []


def run(commits, rules, proj):
    base = len(lanes)
    for r in rules:
        lanes.append(dict(id=r[0], name=r[1], group=r[2], proj=proj, w=0.0, lines=0, top=[]))
    for c in commits:
        acc = collections.Counter(); ln = collections.Counter()
        for a, d, f in c['f']:
            k = classify(rules, f)
            acc[k] += max(1, a + d); ln[k] += a + d
        tot = sum(acc.values())
        keep = {k: v for k, v in acc.items() if v / tot >= 0.08} or dict(acc)
        kt = sum(keep.values())
        for k, v in keep.items():
            w = v / kt
            events.append([int(c['t']), base + k, round(w, 3), ln[k]])
            L = lanes[base + k]; L['w'] += w; L['lines'] += ln[k]
            L['top'].append((ln[k], int(c['t']), c['s'][:110]))
    return len(commits)


vc = load(S + 'commits.txt'); fc = load(S + 'commits-friendly.txt')
nv = run(vc, V, 'Baryn'); nf = run(fc, F, 'Friendly')

keepidx = [i for i, l in enumerate(lanes) if l['w'] > 0]
remap = {old: new for new, old in enumerate(keepidx)}
lanes = [lanes[i] for i in keepidx]
events = sorted([t, remap[l], w, n] for t, l, w, n in events)
for l in lanes:
    l['w'] = round(l['w'], 2)
    l['top'] = [[t, n, s] for n, t, s in sorted(l['top'], reverse=True)[:4]]

# sessions: one with no parent counts as opened by the owner; several opened within 20 s are one sitting
mine = []; spawned = []
for line in open(S + 'sessions.jsonl'):
    if not line.strip():
        continue
    s = json.loads(line); t = ep(s['c'])
    if not (START <= t < END):
        continue
    if s['p'] or s['o'] == 'claude_code_mcp_seed':
        spawned.append([int(t), s.get('f', 0)])
    else:
        mine.append([int(t), s.get('f', 0)])
mine.sort(); spawned.sort()
launches = []
for t, fr in mine:
    if launches and t - launches[-1][0] - launches[-1][2] <= 20:
        launches[-1][1] += 1; launches[-1][2] = t - launches[-1][0]
    else:
        launches.append([t, 1, 0])
launches = [[t, n] for t, n, _ in launches]


def prs(p, proj):
    o = []; m = []; st = dict(opened=0, merged=0, closed=0, open=0); hours = []
    for line in open(p):
        if not line.strip():
            continue
        r = json.loads(line); t = ep(r['c'])
        if START <= t < END:
            o.append([int(t), proj]); st['opened'] += 1
            if r.get('m'):
                st['merged'] += 1; hours.append((ep(r['m']) - t) / 3600)
            elif r.get('x'):
                st['closed'] += 1
            else:
                st['open'] += 1
        if r.get('m') and START <= ep(r['m']) < END:
            m.append([int(ep(r['m'])), proj])
    st['medMergeH'] = round(statistics.median(hours), 1) if hours else None
    return o, m, st


vo, vm, vst = prs(S + 'prs-velocity.jsonl', 0); fo, fm, fst = prs(S + 'prs-friendly.jsonl', 1)
allh = dict(opened=vst['opened'] + fst['opened'], merged=vst['merged'] + fst['merged'], closed=vst['closed'] + fst['closed'], open=vst['open'] + fst['open'])

data = dict(
    start=int(START), end=int(END), tz=0,
    lanes=lanes, events=events,
    launches=launches, sessionsMine=len(mine), spawned=spawned,
    prOpened=sorted(vo + fo), prMerged=sorted(vm + fm),
    pr=dict(Baryn=vst, Friendly=fst),
    counts=dict(baryn=nv, friendly=nf),
    leverageFrom=int(LEVERAGE_FROM), excluded=EXCL,
    sessionsEarly=sum(1 for t, _ in mine if t < LEVERAGE_FROM),
)

# ---- the long view: every commit on a default branch across the account, by week and project ----
def year_block():
    rows = {}
    def add(repo, t, author, sha, parents=1):
        if parents > 1 or sha in rows:
            return
        rows[sha] = (repo, t, author)
    for l in open(S + 'commits.txt', errors='replace'):
        if l.startswith('@@'):
            h, t, a, _ = l[2:].split('|', 3); add('velocity', ep(t), a, h[:10])
    for name in ('year/rest-velocity-platform.jsonl', 'year/rest-friendly.jsonl', 'year/commits.jsonl'):
        if not os.path.exists(S + name):
            continue
        for line in open(S + name):
            if line.strip():
                r = json.loads(line); add(r['r'], ep(r['t']), r['a'] or '', r['s'], r.get('p', 1))
    rows = [r for r in rows.values() if r[1] < END]
    if not rows:
        return None
    rows.sort(key=lambda r: r[1])
    NAMES = {'velocity': 'Baryn', 'velocity-platform': 'Velocity Platform (before Baryn)', 'friendly': 'Friendly'}
    first = rows[0][1]; d0 = datetime.datetime.fromtimestamp(first, UTC)
    w0 = (d0 - datetime.timedelta(days=d0.weekday())).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    weeks = int((END - w0) // (7 * 86400)) + 1
    by = collections.defaultdict(lambda: [0] * weeks); tot = collections.Counter(); fl = {}
    days = set(); months = collections.OrderedDict()
    def cls(a):
        a = a.lower()
        if 'claude' in a: return 0
        if 'codex' in a: return 1
        if 'cursor' in a: return 2
        if 'brandon' in a or 'gobrando' in a or 'brandomoon' in a: return 3
        return 4
    for repo, t, a in rows:
        by[repo][int((t - w0) // (7 * 86400))] += 1; tot[repo] += 1
        fl.setdefault(repo, [t, t]); fl[repo][1] = t
        dt = datetime.datetime.fromtimestamp(t, UTC); days.add(dt.date())
        m = months.setdefault(dt.strftime('%Y-%m'), dict(a=[0] * 5, days=set(), repos=set()))
        m['a'][cls(a)] += 1; m['days'].add(dt.date()); m['repos'].add(repo)
    top = [r for r, _ in tot.most_common(7)]
    projects = [dict(name=NAMES.get(r, r), total=tot[r], first=int(fl[r][0]), last=int(fl[r][1]), weekly=by[r]) for r in top]
    rest = [r for r in tot if r not in top]
    if rest:
        projects.append(dict(name='%d smaller projects' % len(rest), total=sum(tot[r] for r in rest), first=int(min(fl[r][0] for r in rest)), last=int(max(fl[r][1] for r in rest)), weekly=[sum(by[r][i] for r in rest) for i in range(weeks)]))
    ds = sorted(days); best = cur = 1
    for i in range(1, len(ds)):
        cur = cur + 1 if (ds[i] - ds[i - 1]).days == 1 else 1; best = max(best, cur)
    return dict(w0=int(w0), weeks=weeks, projects=projects, commits=len(rows), repos=len(tot), activeDays=len(ds), first=int(first), streak=best,
                months=[dict(m=k, a=v['a'], days=len(v['days']), repos=len(v['repos'])) for k, v in months.items()],
                classes=['Claude', 'Codex', 'Cursor', 'Under your own name', 'Other automation'])

data['year'] = year_block()
json.dump(data, open(S + 'data.json', 'w'), separators=(',', ':'), ensure_ascii=False)
os.makedirs(S + 'out', exist_ok=True)
html = open(S + 'template.html').read()
open(S + 'out/index.html', 'w').write(html)
open(S + 'out/data.json', 'w').write(json.dumps(data, separators=(',', ':'), ensure_ascii=False))
if data['year']:
    y = data['year']; print('year', y['commits'], 'commits', y['repos'], 'repos', y['activeDays'], 'days; streak', y['streak'], [(p['name'], p['total']) for p in y['projects']])
print('commits', nv, nf, 'events', len(events), 'lanes', len(lanes), 'excluded', EXCL)
print('sessions mine', len(mine), 'sittings', len(launches), 'by agents', len(spawned))
print('prs', vst, fst)
print('data bytes', os.path.getsize(S + 'out/data.json'))
