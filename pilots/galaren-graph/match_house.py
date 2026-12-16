"""Whole-house match: Galären design JSON (rooms, kinds, furniture with w×d) + .blend room areas → product graph.
One house (the one with the wing, so every room type is present). Output: house-matches.json."""
import json, re, os, sys, collections
AF = '../../../repo-avatar-factory'
G = '/Users/oskarpeterson/Documents/AI/AGENCY /galaren-lindo'
D = json.load(open(f'{G}/design/galaren-2026.json'))
inv = json.load(open('galaren-inventory.json'))
HOUSE = next(k for k, h in D['houses'].items() if h.get('wing'))
LOT = re.search(r'\d+', HOUSE).group(0)
rooms = {}  # name -> {m2, kind, floor}
for o in inv['objects']:
    p = o['props']
    if str(p.get('lot')) == LOT and p.get('part') == 'room' and p.get('room'):
        n = p['room'].split('-', 2)[-1]; rooms[n] = dict(m2=p.get('m2', 0), kind=p.get('kind'), floor=p.get('floor'), mats=sorted(o['materials']))
cats = {c: [json.loads(l) for l in open(f'{AF}/data/{c}/{c}-catalog.jsonl')] for c in ['golvpoolen', 'newport', 'mjuk', 'kungsangen', 'lampemesteren', 'lampan', 'gripsholm', 'vidaxl-outdoor']}
def twin(brand, rid):
    p = f'{AF}/data/twins/PT_{brand.upper().replace("-", "_")}_{re.sub(r"[^A-Za-z0-9_-]", "_", str(rid))}.json'
    return json.load(open(p)) if os.path.exists(p) else None
def price(r):
    m = re.match(r'([\d.]+)', str(r.get('sale_price') or r.get('price') or '')); return float(m.group(1)) if m else None
def text(r): return (r.get('title', '') + ' ' + r.get('category', '') + ' ' + r.get('material', '') + ' ' + r.get('color', '')).lower()
IN = ['newport', 'mjuk', 'kungsangen']; OUT = ['vidaxl-outdoor']; LAMP = ['lampemesteren', 'lampan', 'newport']; BATH = ['golvpoolen']
NOFURN = ['möbelskydd', 'skydd', 'överdrag', 'reservdel', 'barn', 'docka']
OUTW = ['outdoor', 'utemöbler', 'utesoff', 'trädgård', 'balkong']
R = {  # type: cats, must(all), any(one), avoid, prefer, default height mm
 'bed': (IN, [], ['säng', 'kontinental', 'ramsäng'], ['bäddsoffa', 'sänggavel', 'ben ', 'sängben', 'överkast', 'lakan', 'madrassöverdrag', 'bäddmadrass', 'barn', 'våningssäng', 'kudde', 'bord', 'lampa'], ['kontinental', 'ramsäng'], 1100),
 'nightstand': (IN, [], ['sängbord', 'nattduksbord'], ['lampa', 'hylla', 'valet', 'vägg'], ['ek', 'trä'], 550),
 'wardrobe': (IN, [], ['garderob', 'klädskåp'], ['garderobsdörr', 'krok', 'galge'], ['ek', 'vit'], 2000),
 'rug': (IN, ['matta'], ['ull', 'wool', 'jute', 'bomull'], ['badrumsmatta', 'dörrmatta', 'under', 'gummi', 'utomhus'], ['ull'], 10),
 'runner': (IN, ['matta'], ['gångmatta', 'löpare', 'hallmatta', '80 x', '80x', '70 x'], ['badrum', 'dörrmatta', 'under', 'bordslöpare'], ['ull'], 10),
 'plant': (IN + OUT, [], ['kruka', 'krukor', 'planter'], ['växtnäring', 'jord', 'konstväxt', 'stöd'], ['keramik', 'terrakotta'], 500),
 'armchair': (IN, [], ['fåtölj', 'loungestol', 'lounge chair'], NOFURN + ['pall', 'dyna', 'kudde', 'utomhus', 'trädgård'], ['ek', 'trä', 'linne', 'bouclé'], 780),
 'sidetable': (IN, [], ['sidobord', 'avlastningsbord', 'småbord'], ['utomhus', 'sängbord'], ['ek'], 500),
 'bench': (IN, [], ['bänk', 'sittbänk', 'hallbänk'], ['tv-bänk', 'tvbänk', 'mediabänk', 'utomhus', 'trädgård', 'köksbänk', 'arbetsbänk', 'diskbänk', 'bänkskiva'], ['ek', 'trä'], 450),
 'desk': (IN, [], ['skrivbord', 'arbetsbord'], ['stol', 'lampa', 'barn', 'skiva', 'skärm', 'ben', 'underrede', 'matta', 'ø', 'rund'], ['ek'], 750),
 'chair': (IN, [], ['skrivbordsstol', 'kontorsstol', 'matstol', 'stol'], NOFURN + ['barstol', 'fåtölj', 'dyna', 'utomhus', 'trädgård', 'gung', 'pall', 'set om', 'sits till'], ['ek', 'trä'], 800),
 'kitchen_run': (None,), 'tall_units': (None,), 'island': (None,), 'counter': (None,), 'fireplace': (None,), 'sauna': (None,), 'washer': (None,), 'shelves': (None,),
 'stool': (IN, [], ['barstol', 'barpall'], ['dyna', 'utomhus'], ['ek', 'trä'], 750),
 'pendant': (LAMP, [], ['pendel', 'taklampa'], ['ljuskälla', 'sladd', 'takkopp', 'reservdel', 'skärm till', 'utomhus', 'spot'], ['opal', 'glas', 'linne', 'mässing'], 300),
 'dining': (IN, ['bord'], ['matbord'], ['soffbord', 'sidobord', 'bordsben', 'skiva', 'utomhus', 'duk', 'löpare', 'lampa'], ['ek'], 750),
 'sofa_l': (IN, [], ['hörnsoffa', 'divansoffa', 'schäslong'], NOFURN + ['bäddsoffa', 'dyna', 'kudde', 'utomhus', 'modul ', 'ben'], ['linne', 'ull', 'bouclé'], 800),
 'sofa': (IN, ['soffa'], ['3-sits', '3 sits', 'tresits', '3-sitsig'], NOFURN + ['bäddsoffa', 'dyna', 'kudde', 'utomhus', 'hörn', 'divan', 'ben'], ['linne', 'ull'], 800),
 'coffeetable': (IN, ['soffbord'], [], ['utomhus', 'glas', 'skiva', 'underrede'], ['ek', 'valnöt'], 400),
 'sideboard': (IN, [], ['sideboard', 'skänk', 'byrå'], ['sängbord', 'tv'], ['valnöt', 'ek'], 750),
 'tvbench': (IN, [], ['tv-bänk', 'tv-möbel', 'mediabänk', 'tvbänk', 'tv bänk'], [], ['ek', 'valnöt'], 500),
 'bookcase': (IN, [], ['bokhylla'], ['vägghylla', 'hyllplan', 'konsol', 'skohylla', 'kryddhylla'], ['ek'], 2000),
 'console': (IN, [], ['konsolbord', 'avlastningsbord', 'sideboard'], ['utomhus', 'ø', 'rund'], ['ek', 'valnöt'], 800),
 'vanity': (BATH, [], ['tvättställsskåp', 'kommod', 'badrumsmöbel', 'badrumsmöbelpaket'], ['spegel', 'handtag', 'ben', 'lampa', 'blandare', 'list'], ['ek'], 500),
 'toilet': (BATH, [], ['toalett', 'wc-stol', 'vägghängd toalett', 'golvstående toalett'], ['sits', 'borste', 'papper', 'fixtur', 'knapp', 'tank', 'cistern', 'reservdel', 'rengör'], ['vägghängd'], 400),
 'shower': (BATH, [], ['duschvägg', 'duschhörna', 'duschdörr'], ['list', 'gångjärn', 'tätningslist', 'reservdel', 'handtag', 'rengör'], ['klarglas'], 2000),
 'tub': (BATH, [], ['badkar'], ['tillbehör', 'kudde', 'blandare', 'front', 'avlastningsbord', 'panel', 'ben', 'rengör', 'propp', 'vägg', 'skärm', 'hylla', 'handtag'], ['fristående'], 600),
 'hottub': (OUT + BATH, [], ['badtunna', 'spabad', 'utomhusspa', 'jacuzzi', 'boblebad'], ['lock', 'kemi', 'filter', 'täcke', 'trappa', 'avlastningsbord', 'termometer', 'pump', 'mätare', 'tillbehör', 'blueriiot', 'klor', 'rengör'], ['trä'], 900),
 'odining': (OUT, [], ['matgrupp', 'trädgårdsbord', 'matbord'], ['dyna', 'överdrag', 'parasoll'], ['teak', 'akacia'], 750),
 'lounger': (OUT, [], ['solsäng', 'solstol', 'vilstol', 'schäslong'], ['dyna', 'överdrag'], ['teak', 'akacia'], 400),
 'osofa': (OUT, [], ['loungesoffa', 'trädgårdssoffa', 'utesoffa', 'soffa'], ['dyna', 'överdrag', 'kudde'], ['teak', 'akacia'], 800),
}
FIN = {  # room kind -> floor product rule
 'room': ('Ekgolv', ['golvpoolen'], ['ek'], ['parkett', 'trägolv', 'plank'], ['list', 'lim', 'skruv', 'underlag', 'tröskel', 'rengör', 'sockel', 'olja ', 'lack ', 'trappa'], ['1-stav', 'natur', 'matt']),
 'circ': ('Ekgolv', ['golvpoolen'], ['ek'], ['parkett', 'trägolv', 'plank'], ['list', 'lim', 'skruv', 'underlag', 'tröskel', 'rengör', 'sockel', 'olja ', 'lack ', 'trappa'], ['1-stav', 'natur', 'matt']),
 'open': ('Ekgolv', ['golvpoolen'], ['ek'], ['parkett', 'trägolv', 'plank'], ['list', 'lim', 'skruv', 'underlag', 'tröskel', 'rengör', 'sockel', 'olja ', 'lack ', 'trappa'], ['1-stav', 'natur', 'matt']),
 'wet': ('Klinker', ['golvpoolen'], ['klinker'], ['klinker'], ['list', 'fog', 'lim', 'rengör', 'mosaik', 'dekor'], ['matt', 'kalksten', 'sten']),
 'out': ('Utomhusplattor', ['golvpoolen'], [], ['hestraplattan', 'utomhusklinker', 'terrassplatta', 'utomhusplatta', 'golvplatta'], ['list', 'fog', 'lim', 'rengör', 'verktyg', 'clips', 'fot', 'ställ', 'hörn', 'kant', 'ramp', 'mosaik'], ['grå', 'stone', 'sten']),
}
def dims(r, brand):
    tw = twin(brand, r.get('id'))
    if tw:
        ph = tw.get('physical', {}); dm = ph.get('dimensions_mm'); tier = ph.get('dimensions_tier', 'NONE')
        if dm and tier in ('SOURCE', 'WD_SOURCE_H_DEFAULT'): return [dm.get('width'), dm.get('depth'), dm.get('height')], tier
    m = re.search(r'(\d{2,3})\s*[x×]\s*(\d{2,3})(?:\s*[x×]\s*(\d{2,3}))?\s*cm', r.get('title', '').lower())
    if m: return [int(x) * 10 for x in m.groups() if x], 'title'
    m = re.search(r'ø\s*(\d{2,3})\s*cm', r.get('title', '').lower())
    if m: return [int(m.group(1)) * 10] * 2, 'title'
    return None, 'NONE'
def fit(dm, w, d):
    if not dm or len(dm) < 2 or not dm[0] or not dm[1]: return None
    a = sorted([dm[0], dm[1]]); b = sorted([w, d])
    return round((abs(a[0] - b[0]) / b[0] + abs(a[1] - b[1]) / b[1]) / 2, 3)
POOL = {}
def pool_for(key, rule):
    if key in POOL: return POOL[key]
    cs, must, any_, avoid, prefer = rule[:5]; out = []
    for c in cs:
        for r in cats[c]:
            s = text(r)
            if must and not all(m in s for m in must): continue
            if any_ and not any(a in s for a in any_): continue
            if any(a in s for a in avoid): continue
            if c != 'vidaxl-outdoor' and key not in ('odining', 'lounger', 'osofa', 'hottub', 'plant') and any(a in s for a in OUTW): continue
            pr = price(r)
            if not pr or pr < 50: continue
            dm, tier = dims(r, c)
            out.append(dict(merchant=c, id=r.get('id'), title=r.get('title'), price_sek=pr, link=r.get('affiliate_link'), product_url=r.get('product_url'),
                            dims_mm=dm, tier=tier, prefer_hits=sum(w in s for w in prefer)))
    POOL[key] = out; return out
def best(t, w, d):
    rule = R.get(t)
    if not rule or rule[0] is None: return [], 0
    pool = pool_for(t, rule)
    if not pool: return [], 0
    ps = sorted(p["price_sek"] for p in pool); med = ps[int(len(ps) * .35)]  # anchor at the 35th percentile: mid-market, not luxury
    sc = []
    for p in pool:
        f = fit(p['dims_mm'], w, d)
        sc.append(((round(f, 1) if f is not None else 9), -p['prefer_hits'], abs(p['price_sek'] - med), p, f))
    sc.sort(key=lambda x: x[:3])
    top = []
    for x in sc[:8]:
        q = dict(x[3]); q['fit_err'] = x[4]; top.append(q)
    return top, len(pool)
house = []
for name, r in rooms.items():
    items = []
    for t, cx, cy, w, d, rot in D['furniture'].get(name, []):
        p, n = best(t, w * 1000, d * 1000)
        items.append(dict(type=t, w_m=w, d_m=d, top=p, pick=p[0] if p else None, candidates=n))
    # group identical types for qty
    g = collections.OrderedDict()
    for it in items:
        k = (it['type'], round(it['w_m'], 2), round(it['d_m'], 2))
        if k in g: g[k]['qty'] += 1
        else: g[k] = dict(it, qty=1)
    fk = FIN.get(r['kind'])
    house.append(dict(room=name, m2=r['m2'], kind=r['kind'], floor=r['floor'], finish_rule=fk[0] if fk else None, items=list(g.values())))
# floors: one product per finish type, chosen by the same rule
fins = {}
for kind, fk in FIN.items():
    if fk[0] in fins: continue
    label, cs, must, any_, avoid, prefer = fk
    pool = pool_for('FIN:' + label, (cs, must, any_, avoid, prefer))
    ps = sorted(p['price_sek'] for p in pool); med = ps[len(ps) // 2] if ps else 0
    pool.sort(key=lambda p: (-p['prefer_hits'], abs(p['price_sek'] - med)))
    fins[label] = dict(label=label, top=pool[:6], candidates=len(pool))
json.dump(dict(house=HOUSE, lot=LOT, type=D['houses'][HOUSE]['type'], rooms=house, finishes=fins), open('house-matches.json', 'w'), ensure_ascii=False, indent=1)
for r in house:
    print(f"\n## {r['room']} ({r['m2']} m², {r['kind']}, {r['finish_rule']})")
    for it in r['items']:
        p = it['pick']
        print(f"   {it['qty']}× {it['type']:12s} {it['w_m']}×{it['d_m']} → " + (f"{p['merchant']:13s} {p['price_sek']:>8.0f}  fit={p['fit_err']}  {p['title'][:60]}" if p else 'GAP'))
for k, f in fins.items(): print('\nFINISH', k, f['candidates'], [(p['title'][:50], p['price_sek']) for p in f['top'][:3]])
