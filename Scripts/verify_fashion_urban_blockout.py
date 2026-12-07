"""Reopened-master checks for the clay-review gate. Never saves the file."""
import bpy,bmesh,json,sys,math,collections
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionUrbanBlockout';sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import original_snapshot
from audit_blender_surfaces import audit
import organize_blender_hierarchy as hierarchy
r={'hierarchy':hierarchy.check(),'errors':[]}
before=json.loads((OUT/'unrelated_before.json').read_text(encoding='utf-8'));after=original_snapshot(before.keys())
r['changed_unrelated_objects']=[n for n in before if before[n]!=after[n]]
if r['changed_unrelated_objects']:r['errors'].append('Unrelated data changed')
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
arch=bpy.data.collections['CITY3 | Urban blockout'];objs=list(arch.all_objects)
r['architectural_objects']=len(objs);r['camera']={'lens':s.camera.data.lens,'height':s.camera.matrix_world.translation.z}
r['topology_errors']=[];r['unexpected_materials']=[]
clay=bpy.data.materials['CITY3 | Neutral clay']
for o in objs:
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();bm=bmesh.new();bm.from_mesh(m)
    if any(not e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True)<=0:r['topology_errors'].append(o.name)
    bm.free();ev.to_mesh_clear()
    if list(o.data.materials)!=[clay]:r['unexpected_materials'].append(o.name)
if r['topology_errors'] or r['unexpected_materials']:r['errors'].append('Mesh/material validation')
own=set(bpy.data.collections['LOCATION | Fashion City'].all_objects);newdata={o.data for o in objs}
r['shared_outside_location']=[o.name for o in bpy.data.objects if o not in own and (o.data in newdata or (o.type=='MESH' and clay in list(o.data.materials)))]
if r['shared_outside_location']:r['errors'].append('Shared new data outside location')
r['characters_disabled']=bpy.data.collections['FH | Ангелы'].hide_render
r['no_fog_or_old_architecture']=not any(o.name.startswith(('CITY2 |','FH | Atmospheric','CITY | White')) for o in s.objects)
r['compositing_disabled']=not s.render.use_compositing;r['raytracing_disabled']=not s.eevee.use_raytracing
r['unpacked_file_images']=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
for o in s.objects:
    if o not in objs:o.hide_render=True
surf=audit(s,evaluated=True,distance=.02)
(OUT/'surface_candidates.json').write_text(json.dumps(surf,ensure_ascii=False,indent=2),encoding='utf-8')
local={}
for o in objs:
    bb=[Vector(p) for p in o.bound_box]
    local[o.name]=(o.matrix_world.inverted(),[min(p[i] for p in bb) for i in range(3)],[max(p[i] for p in bb) for i in range(3)])
def contains(o,p):
    inv,lo,hi=local[o.name];q=inv@p
    return all(lo[i]+.0001<q[i]<hi[i]-.0001 for i in range(3))
r['surface_candidates']=len(surf['candidates']);r['hidden_contacts']=[];r['visible_surface_candidates']=[]
for c in surf['candidates']:
    p=Vector(c['point'])+Vector(c['normal'])*.04
    cover=[o.name for o in objs if o.name not in [c['a'],c['b']] and contains(o,p)]
    entry={**c,'covered_by':cover}
    (r['hidden_contacts'] if cover else r['visible_surface_candidates']).append(entry)
if r['visible_surface_candidates']:r['errors'].append('Visible surface candidates')

# Foundation connectivity of whole building assemblies, including touching floor
# bearings. This checks coherent buildings, not only support beneath named bridges.
links={o.name:set() for o in objs};foundation={o.name for o in objs if o['urban_bounds'][2]<=0}
for i,a in enumerate(objs):
    av=list(a['urban_bounds'])
    for b in objs[i+1:]:
        if bool(a['urban_world_axes'])!=bool(b['urban_world_axes']):continue
        bv=list(b['urban_bounds']);over=[min(av[k+3],bv[k+3])-max(av[k],bv[k]) for k in range(3)]
        if min(over)>=-.001 and sum(v>.05 for v in over)>=2:links[a.name].add(b.name);links[b.name].add(a.name)
supported=set(foundation);pending=list(foundation)
while pending:
    for n in links[pending.pop()]-supported:supported.add(n);pending.append(n)
r['components_without_foundation_connection']=sorted(set(links)-supported)
if r['components_without_foundation_connection']:r['errors'].append('Unsupported building parts')

r['walkway_obstructions']=[]
waypoints=[Vector((0,0,.95)),Vector((0,40,.95)),Vector((1.5,75,.95)),Vector((4.5,110,.95)),Vector((4.5,165,.95))]
for a,b in zip(waypoints,waypoints[1:]):
    for step in range(math.ceil((b-a).length/.5)+1):
        p=a.lerp(b,min(1,step*.5/(b-a).length))
        for o in objs:
            if o['urban_role']=='ground':continue
            inv,lo,hi=local[o.name];q=inv@p
            if lo[2]<q.z+.95 and hi[2]>q.z-.9 and all(lo[k]-.35<q[k]<hi[k]+.35 for k in [0,1]):r['walkway_obstructions'].append([list(p),o.name])
if r['walkway_obstructions']:r['errors'].append('Pedestrian route obstruction')

manifest=json.loads((OUT/'architecture_manifest.json').read_text(encoding='utf-8'))
manifest['buildings']=[{'name':o.name,'group':o['urban_group'],'role':o['urban_role'],'lo':list(o['urban_bounds'])[:3],'hi':list(o['urban_bounds'])[3:],'world':bool(o['urban_world_axes'])} for o in objs]
(OUT/'architecture_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'verification.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print('URBAN_CLAY_CHECK '+json.dumps({k:v for k,v in r.items() if k not in ['hierarchy','hidden_contacts','visible_surface_candidates','walkway_obstructions']},ensure_ascii=False),flush=True)
print('SURFACE_PAIRS '+json.dumps([{'a':c['a'],'b':c['b'],'point':c['point'],'normal':c['normal']} for c in r['visible_surface_candidates']],ensure_ascii=False),flush=True)
print('ROUTE_ERRORS '+json.dumps(r['walkway_obstructions'][:6]),flush=True)
assert not r['errors'],r['errors']
