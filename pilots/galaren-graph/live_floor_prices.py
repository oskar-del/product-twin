"""For each house finish, walk ranked Golvpoolen candidates, keep the first whose page still exists (title carries the name), record kr/m²."""
import json, re, time, html, urllib.parse, urllib.request
d = json.load(open('house-matches.json'))
def norm(x): return re.sub(r'[^a-z0-9åäö]+', ' ', x.lower())
for k, f in d['finishes'].items():
    f['live_pick'] = None; seen = set()
    for p in f['top']:
        if p['title'] in seen: continue
        seen.add(p['title'])
        m = re.search(r'url=([^&]+)', p['link'] or ''); u = urllib.parse.unquote(m.group(1)) if m else p['product_url']
        time.sleep(1.5)
        try: s = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Macintosh)'}), timeout=25).read().decode('utf-8', 'ignore')
        except Exception as e: p['live_status'] = f'error {e}'; continue
        title = html.unescape((re.findall(r'<title>(.*?)</title>', s, flags=re.S) or [''])[0])
        words = [w for w in norm(p['title']).split() if len(w) > 3][:4]
        if sum(w in norm(title) for w in words) < max(2, len(words) - 1): p['live_status'] = 'removed'; print('  removed', p['title'][:60]); continue
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S))))
        kk = [float(x.replace(' ', '').replace(',', '.')) for x in re.findall(r'([\d\s]{1,7}(?:,\d+)?)\s*kr\s*/\s*m²', t)]
        p.update(live_status='on sale', live_page_url=u, live_kr_per_m2_shown=kk[:2], live_checked_at=time.strftime('%Y-%m-%d'),
                 live_kr_per_m2=(min(kk[:2]) if len(kk) > 1 and abs(kk[0] - kk[1]) / max(kk[:2]) < .5 else kk[0]) if kk else None)
        if p['live_kr_per_m2']: f['live_pick'] = p; print(f"{k:16s} {p['live_kr_per_m2_shown']} → {p['live_kr_per_m2']} kr/m²  {p['title'][:60]}"); break
json.dump(d, open('house-matches.json', 'w'), ensure_ascii=False, indent=1)
