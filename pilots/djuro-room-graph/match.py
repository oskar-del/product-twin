"""Match every finish and furniture piece in the Djurö room study to product-graph rows.
Inputs: room-inventory.json (from the .blend) + repo-avatar-factory catalogs/twins. Output: matches.json. Nothing typed except the rules."""
import json, re, os, glob
AF = '../../../repo-avatar-factory'
inv = json.load(open('room-inventory.json'))
M2 = inv['materials_by_orientation_m2']
def up(*names): return round(sum(M2.get(n, {}).get('up', 0) for n in names), 1)
def side(*names): return round(sum(M2.get(n, {}).get('side', 0) for n in names), 1)
def obj(prefix):
    return [o for o in inv['objects'] if o['name'].startswith(prefix)]
def bbox(prefix):
    os_ = obj(prefix); return max((o['size_m'] for o in os_), key=lambda s: s[0]*s[1]*s[2]) if os_ else None

cats = {}
for c in ['golvpoolen', 'newport', 'mjuk', 'kungsangen', 'lampemesteren', 'lampan', 'gripsholm', 'vidaxl-outdoor']:
    cats[c] = [json.loads(l) for l in open(f'{AF}/data/{c}/{c}-catalog.jsonl')]
def twin(brand, rid):
    for p in (f'{AF}/data/twins/PT_{brand.upper().replace("-","_")}_{rid}.json', f'{AF}/data/twins/PT_{brand.upper().replace("-","_")}_{re.sub(r"[^A-Za-z0-9_-]","_",rid)}.json'):
        if os.path.exists(p): return json.load(open(p))
    return None
def price(r):
    m = re.match(r'([\d.]+)', str(r.get('sale_price') or r.get('price') or '')); return float(m.group(1)) if m else None
def dims_from_title(t):
    m = re.search(r'(\d{2,3})\s*[x×]\s*(\d{2,3})(?:\s*[x×]\s*(\d{2,3}))?\s*cm', t.lower())
    return [int(x)*10 for x in m.groups() if x] if m else None

T = [  # key, label (sv), kind, qty/area, catalogs, must (all), any (one of), avoid, size target mm (w,d,h or None), note
 dict(k='floor', label='Golv · breda furutiljor, fem toner', kind='finish', m2=up('Tilja • ton 1','Tilja • ton 2','Tilja • ton 3','Tilja • ton 4','Tilja • ton 5'),
      cats=['golvpoolen'], must=['furu'], any=['parkett','trägolv','golvplank','plank'], avoid=['list','lim','spik','skruv','underlag','tröskel','rengör','sockel','olja 1','lack 1','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['xxl','bred','naturolja','vit','lut','pearl'], size=None),
 dict(k='ceiling', label='Innertak · vitlaserad furupanel', kind='finish', m2=M2.get('Takpanel • vitlaserad furu',{}).get('down',0),
      cats=['golvpoolen'], any=['takpanel','panel furu','innertak','pärlspont'], avoid=['list','skruv','badrumspanel','våtrum','vägg','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size=None),
 dict(k='fireplace_tile', label='Kakel · grönvit glasyr (öppen spis)', kind='finish', m2=side('Kakel • grönvit glasyr'),
      cats=['golvpoolen'], must=['kakel'], any=['grön','green','salvia','mint','oliv'], avoid=['list','fog','lim','dekor kit','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size=None),
 dict(k='limestone', label='Bänkskiva · slipad kalksten', kind='finish', m2=up('Slipad kalksten'),
      cats=['golvpoolen'], any=['kalksten','limestone'], avoid=['fog','impregnering','rengöring','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size=None),
 dict(k='decking', label='Däck · vädergrå trall', kind='finish', m2=up('Trall • vädergrå'),
      cats=['vidaxl-outdoor','golvpoolen'], must=['trall'], any=['trall'], avoid=['skruv','olja','rengör','list','kakel','stol','bord','dyna','parasoll','soffa','pall','lounge','clips','verktyg','tillbehör','fäste'], prefer=['grå','trä','wpc'], size=None),
 dict(k='rug', label='Ullmatta vid sittgruppen', kind='piece', qty=1, size=[s*1000 for s in (bbox('Ullmatta') or [5.6,5.5,0])[:2]]+[None],
      cats=['newport','mjuk'], must=['matta'], any=['ull','wool','jute'], avoid=['badrum','dörr','gummi','under','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size_key='rug'),
 dict(k='sofa', label='Soffa · KIVIK, grön klädsel (2,4 m)', kind='piece', qty=1, size=[2280,950,830], ikea='KIVIK',
      cats=['newport','mjuk','kungsangen'], any=['soffa','sofa'], must=['soffa'], avoid=['bädd','dyna','överdrag','ben','kudde','fåtölj','pall','barn','utomhus','möbelskydd','skydd','bordsskiva','matbord','hörn','modul','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['grön','ull','3-sits','4-sits','linne','sammet'], size_key='sofa'),
 dict(k='dining_table', label='Matbord · långbord för tio, såpad ek (2,6 m)', kind='piece', qty=1, size=[2600,1000,750],
      cats=['newport','mjuk','kungsangen'], must=['bord'], any=['matbord','dining','långbord'], avoid=['soffbord','sidobord','avlastning','bordsben','duk','löpare','lampa','utomhus','barn','skiva','möbelskydd','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['ek','oak','plank'], size_key='table'),
 dict(k='dining_chair', label='Matstol · LISABO (×10)', kind='piece', qty=10, size=[450,510,780], ikea='LISABO',
      cats=['newport','mjuk','kungsangen'], any=['matstol','stol'], avoid=['barstol','kontor','fåtölj','dyna','barn','utomhus','pall','gung','rull','möbelskydd','trädgård','set om','pinnstol','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['ek','trä','ask','böj','oak'], size_key='chair'),
 dict(k='coffee_table', label='Soffbord · runt, ek', kind='piece', qty=1, size=[900,900,400],
      cats=['newport','mjuk','kungsangen'], must=['soffbord'], any=['rund','round','ø','ek','oak'], avoid=['utomhus','glas','skiva','underrede','ben ','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['ek','oak','rund','ø'], size_key='table'),
 dict(k='side_table', label='Brickbord · GLADOM', kind='piece', qty=1, size=[450,450,530], ikea='GLADOM',
      cats=['newport','mjuk','kungsangen'], any=['sidobord','brickbord','avlastningsbord','småbord'], avoid=['utomhus','sängbord','skiva','marmor','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['grön','green','metall','rund','ø'], size_key='table'),
 dict(k='reading_chair', label='Lässtol · POÄNG', kind='piece', qty=1, size=[680,820,1000], ikea='POÄNG',
      cats=['newport','mjuk','kungsangen'], any=['fåtölj','lounge','läsfåtölj','armchair'], avoid=['överdrag','dyna','barn','utomhus','pall','kudde','möbelskydd','skydd','skinn','soffa','divan','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['ek','trä','ask','böj','lounge'], size_key='chair'),
 dict(k='floor_lamp', label='Golvlampa · LAUTERS', kind='piece', qty=1, size=[None,None,1490], ikea='LAUTERS',
      cats=['lampemesteren','lampan','newport'], must=['golvlampa'], any=['trä','ask','ek','linne','tyg','skärm'], avoid=['utomhus','reservdel','skärm till','ljuskälla','krom','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], prefer=['trä','ek','ask','linne','tyg','raw'], size_key='lamp'),
 dict(k='pendant', label='Pendel · veckad linneskärm (över matbordet)', kind='piece', qty=len([o for o in obj('Pendel') if 'skärm' in o['name']]) or 1, size=[790,790,None],
      cats=['lampemesteren','lampan','newport'], any=['pendel','taklampa'], must_any2=['linne','plisse','plissé','veckad','tyg','pleat'], prefer=['linne','plisse','plissé','veckad','pleat','natur','beige','vit'], avoid=['ljuskälla','sladd','takkopp','reservdel','skärm till','utomhus','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size_key='lamp'),
 dict(k='cushions', label='Soffkuddar (×3)', kind='piece', qty=3, size=[500,500,None],
      cats=['gripsholm','newport','mjuk'], any=['kuddfodral','prydnadskudde','kudde'], avoid=['huvudkudde','sängkudde','dun','barn','utomhus','dyna','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size_key='cushion'),
 dict(k='bench_cushion', label='Bänkdyna · dimblå linne (fönsterbänk)', kind='piece', qty=1, size=[1860,None,None],
      cats=['gripsholm','newport','mjuk'], any=['dyna','bänkdyna','sittdyna'], avoid=['stolsdyna barn','utomhus','hund','outdoor','utemöbler','utesoffa','utomhus','trädgård','balkong'], size_key='cushion'),
]
def text(r): return (r.get('title','')+' '+r.get('category','')+' '+r.get('material','')+' '+r.get('color','')).lower()
def ok(r, t):
    s = text(r)
    if t.get('must') and not all(m in s for m in t['must']): return False
    if t.get('any') and not any(a in s for a in t['any']): return False
    if t.get('must_any2') and not any(a in s for a in t['must_any2']): return False
    if any(a in s for a in t.get('avoid', [])): return False
    return price(r) is not None
def fit(r, t, brand):
    tw = twin(brand, str(r.get('id'))); d = None; tier = 'NONE'; src = None
    if tw:
        ph = tw.get('physical', {}); tier = ph.get('dimensions_tier', 'NONE'); dm = ph.get('dimensions_mm')
        if dm and tier in ('SOURCE', 'WD_SOURCE_H_DEFAULT'): d = [dm.get('width'), dm.get('depth'), dm.get('height')]; src = ph.get('dimensions_source')
    if not d:
        dt = dims_from_title(r.get('title', ''))
        if dt: d = dt + [None]*(3-len(dt)); src = 'title'
    if not d or not t.get('size'): return d, tier, src, None
    errs = []
    for want, got in zip(t['size'], d):
        if want and got: errs.append(abs(got-want)/want)
    return d, tier, src, (round(sum(errs)/len(errs), 3) if errs else None)
out = []
for t in T:
    pool = []
    for c in t['cats']:
        for r in cats[c]:
            if ok(r, t):
                d, tier, src, e = fit(r, t, c)
                pool.append(dict(merchant=c, id=r.get('id'), title=r.get('title'), price_sek=price(r), image=r.get('image'), link=r.get('affiliate_link'),
                                 product_url=r.get('product_url'), dims_mm=d, dims_source=src, tier=tier, fit_err=e, category=r.get('category')))
    # rank: size-fit first when a target exists, then mid-market price (not the cheapest)
    pref = t.get('prefer', [])
    for p in pool: p['prefer_hits'] = sum(w in (p['title'] or '').lower() for w in pref)
    def key(p): return (round(p['fit_err'], 1) if p['fit_err'] is not None else 9, -p['prefer_hits'], abs((p['price_sek'] or 0) - median))
    prices = sorted(p['price_sek'] for p in pool) or [0]; median = prices[len(prices)//2]
    pool.sort(key=key)
    seen = set(); top = []
    for p in pool:
        sig = (p['merchant'], re.sub(r'\s+\d.*$', '', p['title'] or '')[:30])
        if sig in seen: continue
        seen.add(sig); top.append(p)
        if len(top) == 8: break
    out.append(dict(key=t['k'], label=t['label'], kind=t['kind'], m2=t.get('m2'), qty=t.get('qty'), size_target_mm=t.get('size'), ikea=t.get('ikea'),
                    candidates_total=len(pool), median_price_sek=median if pool else None, top=top))
json.dump(dict(room='Djurö 4:147 · Sällskapsplanet (rumsstudie)', source_blend='Room study/Sällskapsplanet.blend', items=out), open('matches.json', 'w'), ensure_ascii=False, indent=1)
for o in out:
    print(f"\n## {o['label']}  [{o['m2'] or ''}{' m²' if o['m2'] else ''}{('×'+str(o['qty'])) if o['qty'] else ''}]  candidates={o['candidates_total']} median={o['median_price_sek']}")
    for p in o['top']: print(f"   {p['merchant']:13s} {str(p['price_sek']):>8s}  fit={p['fit_err']}  {p['dims_mm']} ({p['dims_source']})  {p['title'][:70]}")
