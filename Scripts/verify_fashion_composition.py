"""Read-only validation after reopening the master: geometry, depth and circulation."""
import bpy,bmesh,sys,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionRebuild'
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import original_snapshot,curves
from audit_blender_surfaces import audit
import organize_blender_hierarchy as hierarchy
r={'hierarchy':hierarchy.check(),'startup_scene':bpy.context.scene.name,'errors':[]}
assert r['startup_scene']==hierarchy.STARTUP_SCENE
before=json.loads((OUT/'unrelated_before.json').read_text(encoding='utf-8'))
after=original_snapshot(before.keys())
r['changed_unrelated_objects']=[n for n in before if before[n]!=after[n]]
if r['changed_unrelated_objects']:r['errors'].append('Unrelated authored data changed')
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | Fashion City'];arch=bpy.data.collections['CITY | 01 Composition']
own=set(root.all_objects);solids=list(arch.all_objects)
r['architecture_objects']=len(solids);r['eye_height_m']=round(s.camera.matrix_world.translation.z,4);r['lens_mm']=s.camera.data.lens
r['new_data_shared_outside_location']=[]
newdata={o.data for o in solids};newmats={m for o in solids for m in o.data.materials if m}
for o in bpy.data.objects:
    if o in own:continue
    if o.data in newdata or (o.type=='MESH' and any(m in newmats for m in o.data.materials)):
        r['new_data_shared_outside_location'].append(o.name)
if r['new_data_shared_outside_location']:r['errors'].append('Shared new editable data')
r['topology_or_normal_errors']=[]
dep=bpy.context.evaluated_depsgraph_get()
for o in solids:
    ev=o.evaluated_get(dep);mesh=ev.to_mesh();bm=bmesh.new();bm.from_mesh(mesh)
    if any(not e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True)<=0:
        r['topology_or_normal_errors'].append(o.name)
    bm.free();ev.to_mesh_clear()
if r['topology_or_normal_errors']:r['errors'].append('Topology or inverted normals')

# A broad 2-cm candidate search also covers nearly coplanar surfaces. Character
# skins and the volume boundary are excluded: neither is modified architecture.
for o in s.objects:
    if o not in solids:o.hide_render=True
surfaces=audit(s,evaluated=True,distance=.02)
(OUT/'surface_candidates.json').write_text(json.dumps(surfaces,ensure_ascii=False,indent=2),encoding='utf-8')
def localbounds(o):
    points=[Vector(p) for p in o.bound_box]
    return o.matrix_world.inverted(),[min(v[i] for v in points) for i in range(3)],[max(v[i] for v in points) for i in range(3)]
bounds={o.name:localbounds(o) for o in solids}
def contains(o,p,margin=0):
    inv,lo,hi=bounds[o.name];v=inv@p
    return all(lo[i]-margin<v[i]<hi[i]+margin for i in range(3))
r['surface_candidates']=len(surfaces['candidates']);r['hidden_surface_contacts']=[];r['visible_surface_defects']=[]
for c in surfaces['candidates']:
    point=Vector(c['point'])+Vector(c['normal'])*.04
    cover=[o.name for o in solids if o.name not in [c['a'],c['b']] and contains(o,point)]
    entry={'a':c['a'],'b':c['b'],'point':c['point'],'covered_by':cover}
    if cover:r['hidden_surface_contacts'].append(entry)
    else:r['visible_surface_defects'].append(entry)
if r['visible_surface_defects']:r['errors'].append('Visible coplanar surfaces need inspection')

r['route_collisions']=[];r['minimum_actor_separation_m']=999
routes=[]
for letter in 'ABCD':
    p=bpy.data.objects['FH Angel '+letter+' | Path']
    fc={f.array_index:f for f in curves(p.animation_data.action) if f.data_path=='location'}
    routes.append((p,fc))
for frame in range(1,601):
    positions=[]
    for path,fc in routes:
        p=Vector((fc[0].evaluate(frame),fc[1].evaluate(frame),.95));positions.append(p)
        for o in solids:
            if 'floor' in o.name:continue
            inv,lo,hi=bounds[o.name];q=inv@p
            if lo[2]<q.z+.95 and hi[2]>q.z-.9 and all(lo[i]-.35<q[i]<hi[i]+.35 for i in [0,1]):
                r['route_collisions'].append([frame,path.name,o.name])
    for i,p in enumerate(positions):
        for q in positions[i+1:]:r['minimum_actor_separation_m']=min(r['minimum_actor_separation_m'],(p-q).length)
if r['route_collisions']:r['errors'].append('Blocked animated route')

# Test the main camera-to-court walking route at human body radius/head clearance.
r['walkway_obstructions']=[]
for y in range(1,160):
    p=Vector((-2,y,.95))
    for o in solids:
        if 'floor' in o.name:continue
        inv,lo,hi=bounds[o.name];q=inv@p
        if lo[2]<q.z+.95 and hi[2]>q.z-.9 and all(lo[i]-.35<q[i]<hi[i]+.35 for i in [0,1]):r['walkway_obstructions'].append([y,o.name])
if r['walkway_obstructions']:r['errors'].append('Main through-route obstructed')
r['elevated_member_supports']={}
for o in solids:
    if not any(w in o.name for w in ['crossing','spanning','transfer','lintel','bridge','inhabited']):continue
    _,lo,hi=bounds[o.name];wl=o.matrix_world@Vector(lo);wh=o.matrix_world@Vector(hi)
    supports=[]
    for other in solids:
        if other==o:continue
        inv,ol,oh=bounds[other.name]
        # Every spanning object and its structural supports are axis-aligned.
        a=inv@wl;b=inv@wh
        if all(min(b[i],oh[i])-max(a[i],ol[i])>.05 for i in range(3)):supports.append(other.name)
    r['elevated_member_supports'][o.name]=supports
    if len(supports)<2:r['errors'].append(o.name+': insufficient bearing')

ref=bpy.data.images['FH | Clothing reference'];r['reference_packed']=bool(ref.packed_file)
r['packed_image_count']=sum(bool(i.packed_file) for i in bpy.data.images)
r['unpacked_file_images']=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
r['engine']=s.render.engine;r['resolution']=[s.render.resolution_x,s.render.resolution_y]
r['removed_props_absent_from_working_scene']=not any(o.name.startswith(('CITY | Public','CITY | Speaker','CITY | Sagging','CITY | White incision','CITY | White vertical','CITY | Large pressure')) for o in s.objects)
(OUT/'verification.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print('COMPOSITION_VERIFICATION '+json.dumps({k:v for k,v in r.items() if k not in ['hierarchy','elevated_member_supports','hidden_surface_contacts']},ensure_ascii=False),flush=True)
assert not r['errors'],r['errors']
