"""Live check for furniture picks (shared by both pilots). For each slot, walk ranked candidates; open the product page
(1 request / 1.5 s, redirects followed). Alive = final URL still a product page AND the product's distinctive name words appear.
Price = schema.org "price" on the page. Keeps the first alive candidate; marks removed ones. Usage: live_pieces.py matches.json"""
import json, re, sys, time, html, urllib.parse, subprocess
def fetch(u):
    for attempt in range(3):
        r = subprocess.run(['curl', '-sL', '-A', 'Mozilla/5.0 (Macintosh)', '--max-time', '30', '-w', '\n__FINAL__%{http_code} %{url_effective}', u], capture_output=True)
        s = r.stdout.decode('utf-8', 'ignore'); i = s.rfind('\n__FINAL__')
        code, _, final = s[i + 10:].partition(' ') if i >= 0 else ('000', '', u)
        body = s[:i] if i >= 0 else ''
        if code == '200' and len(body) > 5000: return body, final
        time.sleep(4 * (attempt + 1))
    return None, final
def url_of(p):
    m = re.search(r'url=([^&]+)', p.get('link') or ''); return urllib.parse.unquote(m.group(1)) if m else p.get('product_url')
STOP = {'soffa', 'matta', 'stol', 'bord', 'sidobord', 'soffbord', 'ullmatta', 'golvlampa', 'taklampa', 'fåtölj', 'loungestol', 'kuddfodral', 'matbord', 'design', 'vardagsrum'}
def check(p):
    u = url_of(p); s, final = fetch(u)
    if s is None: return None, None, final  # could not load: unknown, not removed
    words = [w for w in re.sub(r'[^a-z0-9åäö]+', ' ', html.unescape(p['title']).lower()).split() if len(w) > 3 and w not in STOP][:3]
    hits = sum(s.lower().count(w) > 0 for w in words)
    fp, up = urllib.parse.urlparse(final).path.rstrip('/'), urllib.parse.urlparse(u).path.rstrip('/')
    # same page, or the shop rewrote the slug but kept the product's own id segment (vidaXL)
    path_ok = fp == up or fp.split('/')[-1] == up.split('/')[-1] or str(p.get('id', '')) in final
    alive = path_ok and hits >= max(1, len(words) - 1)
    pr = re.findall(r'"price"\s*:\s*"?([0-9]+(?:\.[0-9]+)?)', s)
    return alive, (float(pr[0]) if pr else None), final
def run(slots, get_top, set_pick):
    for sl in slots:
        for p in get_top(sl):
            time.sleep(1.5)
            alive, price, final = check(p)
            p['live_checked_at'] = time.strftime('%Y-%m-%d')
            if alive is None:
                p['live_status'] = 'not loaded'; print(f"  ???  {p['title'][:60]} (page did not load)"); continue
            p['live_status'] = 'on sale' if alive else 'removed'
            if alive:
                p['feed_price_sek'] = p['price_sek']; p['live_price_sek'] = price
                if price: p['price_sek'] = price
                p['live_page_url'] = final; set_pick(sl, p); print(f"  ok  {p['feed_price_sek']:>8.0f} → {price or '?':>8}  {p['title'][:60]}"); break
            print(f"  GONE {p['title'][:60]} → {final[:70]}")
        else: set_pick(sl, None)
if __name__ == '__main__':
    f = sys.argv[1]; d = json.load(open(f))
    if 'items' in d:  # Djurö room
        slots = [i for i in d['items'] if i['kind'] == 'piece']
        def top(i):
            fits = sorted([p for p in i['top'] if p['fit_err'] is not None], key=lambda p: p['fit_err'])
            return fits + [p for p in i['top'] if p['fit_err'] is None]
        run(slots, top, lambda i, p: i.__setitem__('live_pick', p))
    if 'rooms' in d:  # whole house: check each distinct product once
        cache = {}
        slots = [it for r in d['rooms'] for it in r['items'] if it['top']]
        def top(it):
            fits = [p for p in it['top'] if p['fit_err'] is not None and p['fit_err'] <= .15]
            return fits + [p for p in it['top'] if p not in fits]
        uniq = {}
        for it in slots: uniq.setdefault(json.dumps([p['id'] for p in it['top']]), []).append(it)
        reps = [v[0] for v in uniq.values()]
        run(reps, top, lambda it, p: [x.__setitem__('live_pick', p) for x in uniq[json.dumps([q['id'] for q in it['top']])]])
    json.dump(d, open(f, 'w'), ensure_ascii=False, indent=1)
