"""house-matches.json → index.html (whole-house shopping list). Status is computed, not typed:
match = size fit ≤ 15 %, size unknown = merchant states no size, stand-in = fit > 15 %, gap = no product type in the graph."""
import json, html, re, base64, urllib.parse, collections
d = json.load(open('house-matches.json'))
RATE = {'newport': 9, 'kungsangen': 5, 'mjuk': 5, 'lampemesteren': 8, 'lampan': 14, 'golvpoolen': 3, 'gripsholm': 15, 'vidaxl-outdoor': 6}
NAME = {'newport': 'Newport', 'kungsangen': 'Kungsängen', 'mjuk': 'Mjuk', 'lampemesteren': 'Lampemesteren', 'lampan': 'Lampan', 'golvpoolen': 'Golvpoolen', 'gripsholm': 'Gripsholm', 'vidaxl-outdoor': 'vidaXL'}
SV = {'bed': 'Säng', 'nightstand': 'Sängbord', 'wardrobe': 'Garderob', 'rug': 'Matta', 'runner': 'Gångmatta', 'plant': 'Kruka', 'armchair': 'Fåtölj', 'sidetable': 'Sidobord',
      'bench': 'Bänk', 'desk': 'Skrivbord', 'chair': 'Stol', 'kitchen_run': 'Köksinredning', 'tall_units': 'Högskåp', 'island': 'Köksö', 'counter': 'Bänk (tvätt)', 'fireplace': 'Eldstad',
      'sauna': 'Bastu', 'washer': 'Tvättmaskin/torktumlare', 'shelves': 'Hyllor (skafferi)', 'stool': 'Barstol', 'pendant': 'Pendel', 'dining': 'Matbord', 'sofa_l': 'Schäslongsoffa',
      'sofa': 'Soffa', 'coffeetable': 'Soffbord', 'sideboard': 'Sideboard', 'tvbench': 'Mediabänk', 'bookcase': 'Bokhylla', 'console': 'Konsolbord', 'vanity': 'Kommod + handfat',
      'toilet': 'Toalett', 'shower': 'Duschvägg', 'tub': 'Badkar', 'hottub': 'Spabad (terrass)', 'odining': 'Utebord', 'lounger': 'Solsäng', 'osofa': 'Utesoffa'}
GAPWHY = {'kitchen_run': 'kitchen', 'tall_units': 'kitchen', 'island': 'kitchen', 'counter': 'kitchen', 'washer': 'white goods', 'fireplace': 'fireplace', 'sauna': 'sauna', 'shelves': 'fitted joinery'}
def e(x): return html.escape(html.unescape(str(x)))
def kr(x): return f"{round(x):,}".replace(',', '\u00a0') + '\u00a0kr'
def url(p): return p.get('live_page_url') or (lambda m: urllib.parse.unquote(m.group(1)) if m else p.get('product_url'))(re.search(r'url=([^&]+)', p.get('link') or ''))
def status(it):
    p = it.get('live_pick')
    if not p: return 'gap', None
    f = p.get('fit_err')
    return ('good' if f is not None and f <= .15 else 'size' if f is None else 'standin'), p
LABEL = {'good': 'Matches', 'standin': 'Stand-in', 'size': 'Size unknown', 'gap': 'No match'}
cnt = collections.Counter(); furn = 0; comm = 0; gaps = collections.Counter(); merch = collections.Counter(); rows = []
for r in d['rooms']:
    lines = []
    for it in r['items']:
        st, p = status(it); cnt[st] += it['qty']
        if st == 'gap': gaps[GAPWHY.get(it['type'], it['type'])] += it['qty']
        cost = p['price_sek'] * it['qty'] if p else 0; furn += cost
        if p: comm += cost * RATE[p['merchant']] / 100; merch[p['merchant']] += cost
        lines.append((it, st, p, cost))
    rows.append((r, lines))
# floors
FL = {'room': 'Ekgolv', 'circ': 'Ekgolv', 'open': 'Ekgolv', 'wet': 'Klinker', 'out': 'Utomhusplattor'}
area = collections.Counter(); floor_cost = 0; fl_rows = []
for r in d['rooms']: area[FL[r['kind']]] += r['m2']
for k, a in area.items():
    p = d['finishes'][k]['live_pick']; c = a * p['live_kr_per_m2']; floor_cost += c; comm += c * .03; merch['golvpoolen'] += c
    fl_rows.append((k, a, p, c))
total = furn + floor_cost; n = sum(cnt.values())
TR = {'Ekgolv': 'Oak floor, dry rooms', 'Klinker': 'Porcelain tile, wet rooms', 'Utomhusplattor': 'Outdoor porcelain tile, terrace and patio'}
maxc = max(c for *_, c in fl_rows)
fin = ''.join(f'''<div class="fr"><div class="fn"><b>{TR[k]}</b><a href="{e(url(p))}">{e(p['title'])}</a><small>Golvpoolen · {kr(p['live_kr_per_m2'])}/m² today</small></div>
<div class="fq">{a:.1f} m²</div><div class="fb"><i style="width:{c/maxc*75:.1f}%"></i><span>{kr(c)}</span></div></div>''' for k, a, p, c in sorted(fl_rows, key=lambda x: -x[3]))
def chip(st): return f'<span class="chip {st}">{LABEL[st]}</span>'
rooms_html = ''
for r, lines in rows:
    rc = sum(c for *_, c in lines)
    li = ''.join(f'''<tr><td>{it['qty']} × {e(SV.get(it['type'], it['type']))}<small>{it['w_m']:.2f} × {it['d_m']:.2f} m in the design</small></td>
<td>{f'<a href="{e(url(p))}">{e(p["title"])}</a><small>{NAME[p["merchant"]]}</small>' if p else f'<small>No {GAPWHY.get(it["type"], "product")} supplier in the graph</small>'}</td>
<td>{chip(st)}</td><td class="n">{kr(c) if c else '—'}</td></tr>''' for it, st, p, c in lines)
    rooms_html += f'''<details{' open' if r['room'] in ('Vardagsrum', 'Sovrum 1', 'Kök') else ''}><summary><b>{e(r['room'])}</b><span>{r['floor']} · {r['m2']} m²</span><span class="n">{kr(rc) if rc else '—'}</span></summary>
<div class="scroll"><table class="stack"><thead><tr><th>In the design</th><th>From the graph (price today)</th><th>How good</th><th class="n">Cost</th></tr></thead><tbody>{li}</tbody></table></div></details>'''
mx = max(merch.values())
mbars = ''.join(f'<div class="mb"><span>{NAME[m]} <small>{RATE[m]} %</small></span><i style="width:{v/mx*70:.1f}%"></i><b>{kr(v)}</b></div>' for m, v in merch.most_common())
img = 'data:image/jpeg;base64,' + base64.b64encode(open('house-interior.jpg', 'rb').read()).decode()
page = open('house.tpl.html').read()
V = dict(IMG=img, TOTAL=kr(total), FURN=kr(furn), FLOOR=kr(floor_cost), COMM=kr(comm), N=n, GOOD=cnt['good'], SIZE=cnt['size'], STAND=cnt['standin'], GAP=cnt['gap'],
         BUY=n - cnt['gap'], ROOMS=len(d['rooms']), FIN=fin, ROOMLIST=rooms_html, MERCH=mbars, HOUSE=e(d['house'].title()), TYPE=e(d['type']),
         GAPS=', '.join(f'{k} ({v})' for k, v in gaps.most_common()))
for k, v in V.items(): page = page.replace('{{' + k + '}}', str(v))
open('index.html', 'w').write(page)
print({k: v for k, v in V.items() if k not in ('IMG', 'FIN', 'ROOMLIST', 'MERCH')})
