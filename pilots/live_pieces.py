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
DIM = {'w': r'Bredd', 'd': r'Djup', 'h': r'Höjd', 'l': r'Längd', 'dia': r'Diameter'}
def page_dims(s):
    """Visible 'Bredd 60 cm Djup 46 cm Höjd 55 cm' (Newport, Mjuk). Returns [w, d, h] in mm or None."""
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<style.*?</style>', '', s, flags=re.S))))
    out = {}
    for k, lab in DIM.items():
        m = re.search(lab + r'\s*:?\s*(\d+(?:[.,]\d+)?)\s*(cm|mm)\b', t)
        if m: out[k] = float(m.group(1).replace(',', '.')) * (10 if m.group(2) == 'cm' else 1)
    w = out.get('w') or out.get('l') or out.get('dia'); d = out.get('d') or out.get('dia')
    return [w, d, out.get('h')] if w and d else None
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
    p['page_dims_mm'] = page_dims(s) if alive else None
    return alive, (float(pr[0]) if pr else None), final
def fit2(dm, w, d):
    if not dm or not dm[0] or not dm[1] or not w or not d: return None
    a, b = sorted(dm[:2]), sorted([w, d]); return round((abs(a[0] - b[0]) / b[0] + abs(a[1] - b[1]) / b[1]) / 2, 3)
def run_fit(slots, get_top, set_pick, target, max_tries=8):
    """Like run(), but measures size from each page: stops at the first live candidate within 15 %, otherwise keeps
    the best measured fit (≤ 30 %), otherwise the first live one with no size."""
    for sl in slots:
        tg = tuple(target(sl)) + (None,) * 3; w, d, H = tg[:3]; best = None; first_unknown = None; tries = 0; fits_ok = []
        tops = list(get_top(sl)); fp = sorted(p['price_sek'] for p in tops if p.get('price_sek')); anchor = fp[len(fp) // 2] if fp else 0
        for p in tops:
            if tries >= max_tries: break
            tries += 1; time.sleep(1.5)
            alive, price, final = check(p)
            p['live_checked_at'] = time.strftime('%Y-%m-%d')
            if alive is None: p['live_status'] = 'not loaded'; continue
            p['live_status'] = 'on sale' if alive else 'removed'
            if not alive: print(f"  GONE {p['title'][:60]}"); continue
            p['feed_price_sek'] = p.get('feed_price_sek', p['price_sek']); p['live_price_sek'] = price
            if price: p['price_sek'] = price
            p['live_page_url'] = final
            if p.get('page_dims_mm'):
                p['dims_mm'] = p['page_dims_mm']; p['dims_source'] = 'product page'
                f2 = fit2(p['dims_mm'], w, d)
                if f2 is None and H and len(p['dims_mm']) > 2 and p['dims_mm'][2]:
                    f2 = round(abs(p['dims_mm'][2] - H) / H, 3)  # only height in the design (floor lamp): judge on height
                if f2 is not None: p['fit_err'] = f2
            f = p.get('fit_err')
            if f is not None and f <= .15: fits_ok.append(p)
            if len(fits_ok) >= 4: break
            if f is not None and f <= .30 and (best is None or f < best['fit_err']): best = p
            if f is None and first_unknown is None: first_unknown = p
        # several fit: take the one nearest the candidates' median price (mid-market, not the first or the dearest)
        pick = min(fits_ok, key=lambda q: (-q.get('prefer_hits', 0), abs(q['price_sek'] - anchor))) if fits_ok else (best or first_unknown)
        set_pick(sl, pick)
        print(f"  → {sl.get('type', sl.get('key'))}: " + (f"{pick['title'][:55]}  fit={pick.get('fit_err')}  {pick.get('dims_mm')}" if pick else 'none'))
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
        run_fit(slots, top, lambda i, p: i.__setitem__('live_pick', p), lambda i: tuple((i['size_target_mm'] or [None, None, None])[:3]))
    if 'rooms' in d:  # whole house: check each distinct product once
        cache = {}
        slots = [it for r in d['rooms'] for it in r['items'] if it['top']]
        def top(it):
            fits = [p for p in it['top'] if p['fit_err'] is not None and p['fit_err'] <= .15]
            return fits + [p for p in it['top'] if p not in fits]
        uniq = {}
        for it in slots: uniq.setdefault(json.dumps([p['id'] for p in it['top']]), []).append(it)
        reps = [v[0] for v in uniq.values()]
        run_fit(reps, top, lambda it, p: [x.__setitem__('live_pick', p) for x in uniq[json.dumps([q['id'] for q in it['top']])]],
                lambda it: (it['w_m'] * 1000, it['d_m'] * 1000))
    json.dump(d, open(f, 'w'), ensure_ascii=False, indent=1)
