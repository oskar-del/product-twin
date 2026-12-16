"""Golvpoolen feed price = per pack (Aug 2026 snapshot). For each finish, walk its candidates in rank order, open the product's own page
(1 request / 1.5 s) and keep the first one that still exists: page <title> must carry the product's name. Records today's kr/m².
A product whose link now lands on a category page is marked removed — the feed is older than the shop."""
import json, re, time, html, urllib.parse, urllib.request
d = json.load(open('matches.json'))
def norm(x): return re.sub(r'[^a-z0-9åäö]+', ' ', x.lower())
for it in d['items']:
    if it['kind'] != 'finish': continue
    it['live_pick'] = None
    for p in it['top']:
        if p['merchant'] != 'golvpoolen': continue
        m = re.search(r'url=([^&]+)', p['link'] or ''); u = urllib.parse.unquote(m.group(1)) if m else None
        if not u: continue
        time.sleep(1.5)
        try:
            s = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Macintosh)'}), timeout=25).read().decode('utf-8', 'ignore')
        except Exception as e:
            p['live_status'] = f'error {e}'; continue
        title = html.unescape((re.findall(r'<title>(.*?)</title>', s, flags=re.S) or [''])[0])
        words = [w for w in norm(p['title']).split() if len(w) > 3][:4]
        alive = sum(w in norm(title) for w in words) >= max(2, len(words) - 1)
        p['live_checked_at'] = time.strftime('%Y-%m-%d'); p['live_page_url'] = u; p['live_page_title'] = title.strip()[:120]
        if not alive:
            p['live_status'] = 'removed: link now lands on a category page'; print(f"  removed  {p['title'][:60]}"); continue
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S))))
        k = [float(x.replace(' ', '').replace(',', '.')) for x in re.findall(r'([\d\s]{1,7}(?:,\d+)?)\s*kr\s*/\s*m²', t)]
        p['live_status'] = 'on sale'; p['live_kr_per_m2_shown'] = k[:2]
        # a campaign page shows 'Rek. X kr/m²' then the current price: keep the lower of the product's own two figures
        p['live_kr_per_m2'] = (min(k[:2]) if len(k) > 1 and abs(k[0]-k[1]) / max(k[:2]) < 0.5 else k[0]) if k else None
        it['live_pick'] = p; print(f"{it['label'][:40]:40s} {p['live_kr_per_m2']} kr/m²  ← {p['title'][:55]}"); break
    if not it['live_pick']: print(f"{it['label'][:40]:40s} NO LIVE PRODUCT among top candidates")
json.dump(d, open('matches.json', 'w'), ensure_ascii=False, indent=1)
