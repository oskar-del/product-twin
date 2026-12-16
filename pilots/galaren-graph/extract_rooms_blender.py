"""Run: Blender -b <file.blend> -P extract_rooms_blender.py -- out.json
Per object: world bbox, materials, custom props (lot/floor/room). Per material: area by orientation, also grouped by the
object's room prop (or its parent's / collection's). Read-only: never saves the .blend."""
import bpy, bmesh, json, sys, collections
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
dg = bpy.context.evaluated_depsgraph_get()
def props(ob):
    p = {}
    o = ob
    while o is not None:
        for k in o.keys():
            if k not in p and not k.startswith('_') and isinstance(o[k], (str, int, float)): p[k] = o[k]
        o = o.parent
    return p
orient = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
objs = []
for ob in bpy.context.scene.objects:
    if ob.type != 'MESH' or ob.hide_render: continue
    pr = props(ob); room = f"{pr.get('lot','?')}|{pr.get('floor','?')}|{pr.get('room','?')}"
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(ob.matrix_world)
    mats = collections.Counter()
    for f in bm.faces:
        slot = ob.material_slots[f.material_index].material if f.material_index < len(ob.material_slots) else None
        mn = slot.name if slot else '(none)'; a = f.calc_area(); mats[mn] += a
        nz = f.normal.normalized().z
        orient[room][mn]['up' if nz > 0.7 else ('down' if nz < -0.7 else 'side')] += a
    bm.free(); ev.to_mesh_clear()
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = [min(v[i] for v in bb) for i in range(3)]; hi = [max(v[i] for v in bb) for i in range(3)]
    objs.append({'name': ob.name, 'collection': ob.users_collection[0].name if ob.users_collection else '', 'room_key': room,
                 'size_m': [round(hi[i]-lo[i], 3) for i in range(3)], 'materials': {k: round(v, 3) for k, v in mats.items()}, 'props': pr})
json.dump({'by_room': {r: {m: {o: round(v, 2) for o, v in c.items()} for m, c in ms.items()} for r, ms in orient.items()}, 'objects': objs},
          open(out, 'w'), ensure_ascii=False, indent=1)
print('DONE', len(objs), 'objects', len(orient), 'rooms')
