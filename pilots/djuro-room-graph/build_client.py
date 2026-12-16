"""matches.json → index.html. Picks: best exact size fit within the top 3, then the matcher's order.
Status per slot is an editorial call, written here with its reason so it can be argued with."""
import json, html, re
d = json.load(open('matches.json'))
RATE = {'newport': 9, 'kungsangen': 5, 'mjuk': 5, 'lampemesteren': 8, 'lampan': 14, 'golvpoolen': 3, 'gripsholm': 15, 'vidaxl-outdoor': 6}
NAME = {'newport': 'Newport', 'kungsangen': 'Kungsängen', 'mjuk': 'Mjuk', 'lampemesteren': 'Lampemesteren', 'lampan': 'Lampan', 'golvpoolen': 'Golvpoolen', 'gripsholm': 'Gripsholm', 'vidaxl-outdoor': 'vidaXL'}
STATUS_EN = {  # good | standin | gap, with reason
 'floor': ('good', 'Wide Norrland pine boards, lye and natural oil: the same look as the model.'),
 'ceiling': ('gap', 'No ceiling panel in the graph. Golvpoolen sells floors, tiles and bath; we have no timber merchant.'),
 'fireplace_tile': ('standin', 'Honed olive klinker, not a glazed wall tile. The model’s pale-green glazed kakel is not in the graph.'),
 'limestone': ('standin', 'Limestone floor tile; the model has a limestone countertop slab. No stone-slab supplier in the graph.'),
 'decking': ('standin', 'Plastic deck tile in grey. Wooden decking boards are not in the graph.'),
 'rug': ('standin', 'Largest wool rug in the graph is 3 × 5 m; the model’s rug is 5.6 × 5.5 m.'),
 'sofa': ('size', 'Green four-seat sofa. The merchant states no size, so it cannot be placed to scale yet.'),
 'dining_table': ('good', '240 × 110 cm, within 6 % of the model’s table. Seats ten with the ends.'),
 'dining_chair': ('size', 'Wooden dining chair; no merchant-stated size, so fit is by type only.'),
 'coffee_table': ('good', 'Round oak table, Ø 85 cm: within 6 % of the model.'),
 'side_table': ('good', '45 × 45 cm: within 2 % of GLADOM.'),
 'reading_chair': ('size', 'Low wood-frame lounge chair; no stated size.'),
 'floor_lamp': ('good', 'Ø 30 cm textile shade on a wood stand, 150 cm: LAUTERS’ height.'),
 'pendant': ('good', 'Linen shade, Ø 80 cm: the model’s pendant size.'),
 'cushions': ('good', '50 × 50 cm covers. Inner cushions are sold separately.'),
 'bench_cushion': ('gap', 'Nothing near 1.86 m long. The window-bench cushion would be made to measure.'),
}
STATUS = {
 'floor': ('good', 'Breda norrländska furubrädor, lutade och naturoljade: samma uttryck som i modellen.'),
 'ceiling': ('gap', 'Ingen takpanel hos våra leverantörer ännu. Nästa steg: en trävaruleverantör.'),
 'fireplace_tile': ('standin', 'Slipad olivgrön klinker. Modellens ljusgröna glaserade kakel finns inte ännu.'),
 'limestone': ('standin', 'Kalkstensklinker; modellen har en bänkskiva i massiv kalksten. Stenleverantör saknas ännu.'),
 'decking': ('standin', 'Grå trallplatta i komposit. Trätrall i vädergrått saknas ännu.'),
 'rug': ('standin', 'Största ullmattan är 3 × 5 m; modellens matta är 5,6 × 5,5 m och kan beställas i mått.'),
 'sofa': ('size', 'Grön fyrsitssoffa. Butiken anger inga mått, så den kan inte placeras skalenligt ännu.'),
 'dining_table': ('good', '240 × 110 cm, inom 6 % av modellens bord. Tio platser med kortsidorna.'),
 'dining_chair': ('size', 'Stol i trä; butiken anger inga mått.'),
 'coffee_table': ('good', 'Runt ekbord, Ø 85 cm, inom 6 % av modellens bord.'),
 'side_table': ('good', '45 × 45 cm, inom 2 % av modellens brickbord.'),
 'reading_chair': ('size', 'Låg loungestol med träram; inga angivna mått.'),
 'floor_lamp': ('good', 'Textilskärm Ø 30 cm på trästativ, 150 cm hög.'),
 'pendant': ('good', 'Linneskärm Ø 80 cm: modellens pendelstorlek.'),
 'cushions': ('good', 'Kuddfodral 50 × 50 cm; innerkuddar köps separat.'),
 'bench_cushion': ('gap', 'Inget nära 1,86 m. Fönsterbänkens dyna sys på mått.'),
}
LABEL = {'good': 'Matchar', 'standin': 'Ersättare', 'size': 'Mått saknas', 'gap': 'Saknas'}
LBL_SV = {'floor':'Golv · breda furutiljor','ceiling':'Innertak · vitlaserad furupanel','fireplace_tile':'Kakel · öppna spisen','limestone':'Bänkskiva · slipad kalksten','decking':'Däck · vädergrå trall',
 'rug':'Ullmatta vid soffgruppen','sofa':'Soffa · grön klädsel, 2,4 m','dining_table':'Matbord · långbord för tio','dining_chair':'Matstolar (×10)','coffee_table':'Soffbord · runt, ek',
 'side_table':'Brickbord','reading_chair':'Lässtol','floor_lamp':'Golvlampa','pendant':'Pendlar · veckad linneskärm (×2)','cushions':'Soffkuddar (×3)','bench_cushion':'Bänkdyna · fönsterbänken'}

def pick(it):
    if it['kind'] == 'finish': return it.get('live_pick')
    if 'live_pick' in it: return it['live_pick']
    if not it['top']: return None
    fits = [p for p in it['top'] if p['fit_err'] is not None]
    return min(fits, key=lambda p: p['fit_err']) if fits else it['top'][0]
def e(x): return html.escape(html.unescape(str(x)))
def kr(x): return f"{round(x):,}".replace(',', ' ') + ' kr'
def url(p):
    m = re.search(r'url=([^&]+)', p.get('link') or '')
    import urllib.parse
    return p.get('live_page_url') or (urllib.parse.unquote(m.group(1)) if m else p.get('product_url'))
rows_f, rows_p = [], []
tot = {'finish': 0, 'piece': 0}; comm = 0; count = {'good': 0, 'standin': 0, 'size': 0, 'gap': 0}
for it in d['items']:
    st, why = STATUS[it['key']]; p = pick(it); count[st] += 1
    if it['kind'] == 'finish':
        m2 = round(it['m2'], 1); price = p.get('live_kr_per_m2') if p else None
        cost = m2 * price if price else 0; tot['finish'] += cost; comm += cost * RATE.get(p['merchant'], 0) / 100 if p else 0
        rows_f.append(dict(it=it, p=p, st=st, why=why, m2=m2, price=price, cost=cost))
    else:
        if st == 'gap': p = None
        elif p and it['key'] != 'rug' and p.get('fit_err') is not None and p['fit_err'] <= .15:
            # measured (product page or feed): the label follows the number
            if st != 'good': count[st] -= 1; count['good'] += 1
            st = 'good'; sz = ' × '.join(str(round(x / 10)) for x in (p.get('dims_mm') or [])[:2] if x)
            COLOUR = {'sofa': 'grön'}
            if it['key'] in COLOUR and COLOUR[it['key']] not in p['title'].lower():
                count['good'] -= 1; count['standin'] += 1; st = 'standin'
                why = 'Rätt storlek, men ingen grön tresitssoffa i den storleken finns hos våra leverantörer; visas i ' + p['title'].split()[-1] + '.'
                continue_why = True
            if it['key'] == 'floor_lamp' and (p.get('dims_mm') or [0, 0, 0])[2]:
                why = f"{round(p['dims_mm'][2] / 10)} cm hög, inom {round(p['fit_err'] * 100)} % av modellens lampa."
            elif st == 'good': why = f"{sz} cm, inom {round(p['fit_err'] * 100)} % av modellens mått."
        cost = (p['price_sek'] * it['qty']) if p else 0; tot['piece'] += cost; comm += cost * RATE.get(p['merchant'], 0) / 100 if p else 0
        rows_p.append(dict(it=it, p=p, st=st, why=why, cost=cost))
total = tot['finish'] + tot['piece']; n = len(d['items'])
maxf = max(r['cost'] for r in rows_f) or 1
def chip(st): return f'<span class="chip {st}">{LABEL[st]}</span>'
fin = ''.join(f'''<div class="fr"><div class="fn"><b>{e(LBL_SV[r['it']['key']])}</b>{chip(r['st'])}<small>{e(r['why'])}</small>
{f'<a href="{e(url(r["p"]))}">{e(r["p"]["title"])}</a> · {NAME[r["p"]["merchant"]]}' if r['p'] else ''}</div>
<div class="fq">{str(r['m2']).replace('.',',')} m²{f" × {kr(r['price'])}/m²" if r['price'] else ''}</div>
<div class="fb"><i style="width:{r["cost"]/maxf*75:.1f}%"></i><span>{kr(r['cost']) if r['cost'] else '—'}</span></div></div>''' for r in rows_f)
def size(p):
    dm = p.get('dims_mm') if p else None
    return ' × '.join(str(round(x/10)) for x in dm if x) + ' cm' if dm and any(dm) else 'mått ej angivna'
pcs = ''.join(f'''<tr><td><b>{e(LBL_SV[r['it']['key']])}</b></td>
<td>{f'<a href="{e(url(r["p"]))}">{e(r["p"]["title"])}</a><small>{NAME[r["p"]["merchant"]]} · {size(r["p"])}</small>' if r['p'] else '<small>—</small>'}</td>
<td>{chip(r['st'])}<small>{e(r['why'])}</small></td>
<td class="n">{kr(r['cost']) if r['cost'] else '—'}{f"<small>{r['it']['qty']} × {kr(r['p']['price_sek'])}</small>" if r['p'] and r['it']['qty'] > 1 else ''}</td></tr>''' for r in rows_p)
import base64
img = lambda f: 'data:image/jpeg;base64,' + base64.b64encode(open(f, 'rb').read()).decode()
page = open('page-client-sv.tpl.html').read()
for k, v in dict(TOP=img('room-top.jpg'), EYE=img('room-eye.jpg'), FIN=fin, PCS=pcs, TOTAL=kr(total), TF=kr(tot['finish']), TP=kr(tot['piece']),
                 COMM=kr(comm), N=n, GOOD=count['good'], STAND=count['standin'], SIZE=count['size'], GAP=count['gap'], BUY=n - count['gap'],
                 CANDS=f"{sum(i['candidates_total'] for i in d['items']):,}".replace(',', ' ')).items():
    page = page.replace('{{' + k + '}}', str(v))
open('djuro-sallskapsplanet-sv.html', 'w').write(page)
print(f"total {total:.0f}  finishes {tot['finish']:.0f}  pieces {tot['piece']:.0f}  commission {comm:.0f}  {count}")
