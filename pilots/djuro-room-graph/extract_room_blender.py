"""Run: Blender -b <file.blend> -P extract_room_blender.py -- out.json
Every material's measured face area (world space) and every object's world bounding box. Read-only: never saves the .blend."""
import bpy, bmesh, json, sys, collections
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
dg = bpy.context.evaluated_depsgraph_get()
area = collections.Counter(); orient = collections.defaultdict(collections.Counter); objs = []
for ob in bpy.context.scene.objects:
    if ob.type != 'MESH': continue
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(ob.matrix_world)
    per = collections.Counter()
    for f in bm.faces:
        slot = ob.material_slots[f.material_index].material if f.material_index < len(ob.material_slots) else None
        mn = slot.name if slot else '(none)'; a = f.calc_area(); per[mn] += a
        nz = f.normal.normalized().z
        orient[mn]['up' if nz > 0.7 else ('down' if nz < -0.7 else 'side')] += a
    bm.free(); ev.to_mesh_clear()
    area.update(per)
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    objs.append({'name': ob.name, 'collection': ob.users_collection[0].name if ob.users_collection else '',
                 'size_m': [round(hi.x-lo.x, 3), round(hi.y-lo.y, 3), round(hi.z-lo.z, 3)],
                 'materials': {k: round(v, 3) for k, v in per.items()},
                 'props': {k: (v if isinstance(v, (str, int, float)) else str(v)) for k, v in ob.items() if not k.startswith('_')}})
json.dump({'materials_by_orientation_m2': {k: {o: round(v, 2) for o, v in c.items()} for k, c in orient.items()}, 'materials_m2': {k: round(v, 2) for k, v in area.most_common()}, 'objects': objs}, open(out, 'w'), ensure_ascii=False, indent=1)
print('DONE', len(objs), 'objects', len(area), 'materials')
