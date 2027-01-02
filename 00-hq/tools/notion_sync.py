#!/usr/bin/env python3
"""Keep the "Kalpa tasks & PRs" table in Sir's Notion wiki current (22 Dec 2026).

Runs on a free GitHub runner (.github/workflows/notion-sync.yml). No AI model and no Claude: it reads the open pull
requests from GitHub, and the ones closed in the last few days, and writes rows through the Notion API. Only rows whose
"Sync key" starts with "pr-" are touched; "task-..." rows are kept by people and agents and left alone.

Needs: secret NOTION_TOKEN (a Notion internal integration connected to the "Kalpa Labs Wiki" page), and optionally
variable NOTION_TASKS_DB (defaults to the wiki's table). Without NOTION_TOKEN it prints a notice and exits 0.
Never writes links, addresses or secrets into Notion: titles are stripped of URLs.
"""
import datetime, json, os, re, sys, urllib.request, urllib.error

DEFAULT_DB = "43e13b417b7c81baa852d0fdfac266dd"
NOTION = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
LOOKBACK_DAYS = 3  # the job runs six times a day; three days also covers missed runs

RULES = [('review/|whole-company', 'Company'), ('thali|photo-studio|kids|apps/', 'Micro-apps'),
         ('motion|ui-v2|ui/', 'Website'), ('map-story|mapstory', 'Map Story'), ('pinveil', 'PinVeil'),
         ('tab-lifeboat|tl-|lifeboat', 'Tab Lifeboat'), ('chat vault|next-extensions', 'AI Chat Vault'),
         ('gold|ict|kalpagr|\\bea\\b', 'Gold bot'), ('chart-story|chart story', 'Chart Story'),
         ('kit|tet|tracker|reviews|\\bb3\\b', 'Exam kits'), ('micro', 'Micro-apps'), ('botbhai|\\bb1\\b', 'BotBhai'),
         ('deals|\\bb5\\b', 'Telugu Deals'), ('template', 'Agent template'),
         ('site|home|skin|repo link|worldwide|seo', 'Website')]
TEAMS = {'b1': 'BotBhai team', 'b2': 'Micro-apps team', 'b3': 'Kits team', 'b4': 'Extensions team',
         'b5': 'Deals team', 'b7': 'Trading team', 'b8': 'Micro-apps team', 'b11': 'Deploy team',
         'coder': 'Coder agent', 'agents': 'Agent team', 'research': 'Research team', 'review': 'Review team',
         'ops': 'Ops team'}
BY_PRODUCT = {'Gold bot': 'Trading team', 'Exam kits': 'Kits team', 'Tab Lifeboat': 'Extensions team',
              'AI Chat Vault': 'Extensions team', 'Website': 'Site team', 'Micro-apps': 'Micro-apps team',
              'Map Story': 'Micro-apps team', 'PinVeil': 'Micro-apps team', 'Chart Story': 'Micro-apps team',
              'BotBhai': 'BotBhai team', 'Telugu Deals': 'Deals team'}


def product(title, branch):
    s = (title + ' ' + branch).lower()
    for pat, name in RULES:
        if re.search(pat, s):
            return name
    return 'Company'


def owner(title, branch):
    m = re.match(r'(b\d+)\b', title.lower()) or re.match(r'(b\d+)\b', branch.lower())
    if m and m.group(1) in TEAMS:
        return TEAMS[m.group(1)]
    prefix = branch.split('/')[0]
    if prefix in TEAMS:
        return TEAMS[prefix]
    return BY_PRODUCT.get(product(title, branch), 'Engineering team')


def clean(text):
    """Plain title for Notion: no links, no long strings that look like keys."""
    text = re.sub(r'(https?://\S+|www\.\S+|\S*github\.com\S*|\S*gitlab\S*)', '', text)
    text = re.sub(r'\b[A-Za-z0-9_\-]{32,}\b', '', text)
    return re.sub(r'\s{2,}', ' ', text).strip()[:200] or 'Untitled'


def row_for(pr):
    title, branch = pr['title'], pr['head']['ref']
    if pr.get('merged_at'):
        status = 'Done'
    elif pr.get('state') == 'closed':
        status = 'Closed'
    else:
        status = 'Draft PR' if pr.get('draft') else 'Open PR'
    return {'key': 'pr-%d' % pr['number'], 'title': clean(title), 'product': product(title, branch),
            'status': status, 'number': pr['number'], 'owner': owner(title, branch),
            'updated': (pr.get('updated_at') or '')[:10]}


def notion_props(r):
    return {'Title': {'title': [{'text': {'content': r['title']}}]},
            'Product': {'select': {'name': r['product']}},
            'Status': {'select': {'name': r['status']}},
            'PR number': {'number': r['number']},
            'Owner agent': {'rich_text': [{'text': {'content': r['owner']}}]},
            'Updated': {'date': {'start': r['updated']}} if r['updated'] else {'date': None},
            'Sync key': {'rich_text': [{'text': {'content': r['key']}}]}}


def recently_closed(prs, now_iso, days=LOOKBACK_DAYS):
    """Closed pull requests whose closing time is within the last `days` days (ISO times in UTC)."""
    now = datetime.datetime.strptime(now_iso[:19], '%Y-%m-%dT%H:%M:%S')
    cutoff = (now - datetime.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%S')
    return [p for p in prs if (p.get('closed_at') or '')[:19] >= cutoff]


def plan(existing, open_prs, closed_lookup, recent_closed=()):
    """existing: {key: {'id', 'status'}}; returns list of (action, page_id_or_None, row).

    recent_closed: pull requests closed in the last few days. One that opened and merged between two runs was never
    in open_prs, so it gets its row here (1 Jan 2027: 123 such were missing from the table)."""
    out, seen = [], set()
    for pr in open_prs:
        r = row_for(pr)
        seen.add(r['key'])
        page = existing.get(r['key'])
        out.append(('update', page['id'], r) if page else ('create', None, r))
    for key, page in existing.items():
        if not key.startswith('pr-') or key in seen or page.get('status') in ('Done', 'Closed'):
            continue
        pr = closed_lookup(int(key[3:]))
        if pr:
            out.append(('update', page['id'], row_for(pr)))
    for pr in recent_closed:
        r = row_for(pr)
        if r['key'] not in existing and r['key'] not in seen:
            seen.add(r['key'])
            out.append(('create', None, r))
    return out


def _req(url, token, method='GET', body=None, notion=False):
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/json',
               'User-Agent': 'kalpa-notion-sync'}
    if notion:
        headers['Notion-Version'] = NOTION_VERSION
        headers['Content-Type'] = 'application/json'
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read() or b'{}')


def main():
    ntoken = os.environ.get('NOTION_TOKEN', '').strip()
    if not ntoken:
        print('notion-sync: NOTION_TOKEN secret is not set yet; nothing to do.')
        return 0
    gtoken, repo = os.environ['GH_TOKEN'], os.environ['GITHUB_REPOSITORY']
    db = os.environ.get('NOTION_TASKS_DB', '').strip() or DEFAULT_DB
    gh = 'https://api.github.com/repos/' + repo
    open_prs, page = [], 1
    while True:
        batch = _req('%s/pulls?state=open&per_page=100&page=%d' % (gh, page), gtoken)
        open_prs += batch
        if len(batch) < 100:
            break
        page += 1
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    recent = recently_closed(_req('%s/pulls?state=closed&sort=updated&direction=desc&per_page=100' % gh, gtoken),
                             now_iso)
    existing, cursor = {}, None
    while True:
        body = {'page_size': 100}
        if cursor:
            body['start_cursor'] = cursor
        res = _req('%s/databases/%s/query' % (NOTION, db), ntoken, 'POST', body, notion=True)
        for p in res.get('results', []):
            pr_ = p.get('properties', {})
            key = ''.join(t.get('plain_text', '') for t in pr_.get('Sync key', {}).get('rich_text', []))
            status = (pr_.get('Status', {}).get('select') or {}).get('name')
            if key:
                existing[key] = {'id': p['id'], 'status': status}
        if not res.get('has_more'):
            break
        cursor = res.get('next_cursor')

    def closed_lookup(n):
        try:
            return _req('%s/pulls/%d' % (gh, n), gtoken)
        except urllib.error.HTTPError:
            return None

    made = changed = 0
    for action, pid, r in plan(existing, open_prs, closed_lookup, recent):
        if action == 'create':
            _req(NOTION + '/pages', ntoken, 'POST',
                 {'parent': {'database_id': db}, 'properties': notion_props(r)}, notion=True)
            made += 1
        else:
            _req('%s/pages/%s' % (NOTION, pid), ntoken, 'PATCH', {'properties': notion_props(r)}, notion=True)
            changed += 1
    print('notion-sync: %d open PRs, %d rows added, %d rows updated' % (len(open_prs), made, changed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
