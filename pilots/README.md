# Pilots: 3D house model → product graph

Two pilots that turn a designed house model into a buyable shopping list from the product graph
(`repo-avatar-factory/data/<merchant>/*-catalog.jsonl` + `data/twins/`). No 3D changes, no paid APIs.

| Pilot | Source | What it tests |
|---|---|---|
| `djuro-room-graph/` | Djurö 4:147 room study `Sällskapsplanet.blend` (Concept Casa) | one room: named finishes with measured areas + 16 named pieces |
| `galaren-graph/` | Galären design `galaren-2026.json` + `galaren-2026.blend` (AGENCY/galaren-lindo) | whole house: 22 rooms, 91 pieces, floors by room type |

Rerun everything (about 5–10 min, 1 request / 1.5 s per shop page):

```bash
"product twin/repo-brain/pilots/run_all.sh"
```

## Pipeline

1. **Extract** — headless Blender reads the .blend (the GLBs are Draco-compressed): per material, face area split
   up / down / side, so a floor counts its top faces only; per object, world bounding box and custom props.
   `extract_room_blender.py`, `galaren-graph/extract_rooms_blender.py`.
2. **Match** — per slot: type rules (must / any / avoid words) over 8 merchant catalogs, ranked by size fit
   (twin `dimensions_mm` at tier SOURCE or WD_SOURCE_H_DEFAULT, else W×D in the title), then preference words,
   then closeness to a mid-market price. `match.py`, `match_house.py`.
3. **Live check, finishes** — opens each Golvpoolen product page, confirms the page title still names the product
   (a removed product lands on a category page), reads today's kr/m². `live_finish_prices.py`, `live_floor_prices.py`.
4. **Live check, furniture** — `live_pieces.py`: opens up to 8 candidates per slot, retries failed loads (a failed
   load is "not loaded", never "removed"), accepts shop slug rewrites (vidaXL), reads today's schema.org price and the
   page's own dimensions ("Bredd 60 cm Djup 46 cm Höjd 55 cm" on Newport and Mjuk), and keeps the first live
   product within 15 % of the design size, else the best measured fit ≤ 30 %, else the first live one with no size.
5. **Pages** — `build_page.py` (internal, EN, with commission), `build_client.py` (Swedish client PDF, no
   commission, every product a link), `build_house_page.py`.

## What the pilots showed (2026-12-16)

- The feeds are months old: 1 of 12 Djurö picks and ~10 Galären candidates had left the shop; prices moved up to 30 %.
  Never quote a feed price to a client without step 4.
- Finishes need no 3D work: area × live kr/m². Furniture is held back by missing sizes in the feeds.
- Gaps are whole categories with no supplier: kitchen, white goods, sauna, fireplace, fitted joinery,
  ceiling panels / wooden decking (timber), stone countertops.

Status labels: **Matches** = right type, size within 15 % (10 % in the Djurö room); **Size unknown** = merchant states
no size; **Stand-in** = nearest product, differs in an important way; **No match** = no supplier for that kind of product.
