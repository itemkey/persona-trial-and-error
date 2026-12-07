"""Reopen-and-check the exterior clothing set; reports candidates, never edits the master."""
import bpy,bmesh,json,sys,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionCity'
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import original_snapshot,curves
import organize_blender_hierarchy as hierarchy
from audit_blender_surfaces import audit

report={'hierarchy':hierarchy.check(),'errors':[]};errors=report['errors']
baseline=json.loads((ROOT/'Artifacts/FashionHall/original_data.json').read_text(encoding='utf-8'))
current=original_snapshot(baseline.keys())
report['changed_original_objects']=[n for n in baseline if baseline[n]!=current[n]]
if report['changed_original_objects']:errors.append('Changed original authored data')
asset_before=json.loads((OUT/'angel_source_before.json').read_text(encoding='utf-8'))
report['stock_angel_unchanged']=original_snapshot(asset_before.keys())==asset_before
if not report['stock_angel_unchanged']:errors.append('Stock ANGEL changed')
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
assert s.render.resolution_x==1920 and s.render.resolution_y==1080
assert (s.frame_start,s.frame_end,s.render.fps)==(1,600,30)
assert 'FH | Ceiling' not in bpy.data.objects
assert bpy.data.images['FH | Clothing reference'].packed_file
report['height_range_m']=[min(o.dimensions.z for o in s.objects if o.get('city_solid')),max(o.dimensions.z for o in s.objects if o.get('city_solid'))]
report['scene_objects']=len(s.objects)
report['camera_height_m']=bpy.data.objects['FH | Camera composition'].location.z
report['lens_mm']=s.camera.data.lens
stocks=[bpy.data.collections['PERSONA'],bpy.data.collections['ANGEL']]
actors=[bpy.data.collections['FH Angel '+chr(65+i)] for i in range(7)]
seen=set();seenmat=set();seengroups=set();seenactions=set()
for col in stocks+actors:
    own=set(col.all_objects)
    data={o.data for o in own if o.data}
    data|={o.data.shape_keys for o in own if o.type=='MESH' and o.data.shape_keys}
    mats={m for o in own if o.type=='MESH' and not o.hide_render for m in o.data.materials if m}
    groups={m.node_group for o in own for m in o.modifiers if m.type=='NODES' and m.node_group}
    actions={st.action for o in own if o.animation_data for tr in o.animation_data.nla_tracks for st in tr.strips if st.action}
    if (data & seen) or (mats & seenmat) or (groups & seengroups) or (actions & seenactions):errors.append(col.name+': shared editable data')
    seen|=data;seenmat|=mats;seengroups|=groups;seenactions|=actions
    for o in own:
        if o.type=='ARMATURE':
            for p in o.pose.bones:
                if p.custom_shape and p.custom_shape not in own:errors.append(o.name+': external controller')
                for c in p.constraints:
                    for key in ['target','pole_target']:
                        if getattr(c,key,None) and getattr(c,key) not in own:errors.append(o.name+': external IK target')
        for m in o.modifiers:
            if m.type=='ARMATURE' and m.object not in own:errors.append(o.name+': external armature')
        if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
            for f in o.data.shape_keys.animation_data.drivers:
                for var in f.driver.variables:
                    for t in var.targets:
                        if isinstance(t.id,bpy.types.Object) and t.id not in own:errors.append(o.name+': external corrective driver')

roots=[bpy.data.objects['FH Angel '+chr(65+i)+' | Path'] for i in range(7)]
solids=[]
for o in s.objects:
    if o.type=='MESH' and (o.get('city_solid') or o.name.startswith(('CITY | Empty public bench','CITY | Speaker pole','CITY | Civic pedestrian platform'))):
        pts=[o.matrix_world@Vector(v) for v in o.bound_box]
        solids.append((o.name,[min(v[j] for v in pts) for j in range(3)],[max(v[j] for v in pts) for j in range(3)]))
path_errors=[];separation=999
for frame in range(1,601):
    positions=[]
    for root in roots:
        fs={f.array_index:f for f in curves(root.animation_data.action) if f.data_path=='location'}
        p=Vector((fs[0].evaluate(frame),fs[1].evaluate(frame),0));positions.append(p)
        if not (-123<p.x<123 and -10<p.y<342):path_errors.append((frame,root.name,'perimeter'))
        for name,lo,hi in solids:
            if lo[0]-.32<p.x<hi[0]+.32 and lo[1]-.32<p.y<hi[1]+.32:path_errors.append((frame,root.name,name))
    for i,p in enumerate(positions):
        for q in positions[i+1:]:separation=min(separation,(p-q).length)
report['path_collisions']=path_errors[:20];report['path_collision_count']=len(path_errors);report['minimum_person_separation_m']=separation
if path_errors:errors.append('Route intersects architecture or furniture')
if separation<.75:errors.append('Crowd collision')
ground=[]
for root in roots:
    prefix=root.name.removesuffix(' | Path');body=bpy.data.objects[prefix+' | Body'];zs=[]
    for f in range(1,int(root['cycle_frames'])+1):
        s.frame_set(f);ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
        zs.append(min((ev.matrix_world@v.co).z for v in m.vertices));ev.to_mesh_clear()
    ground.append({'actor':prefix,'min_m':min(zs),'max_m':max(zs),'cycle_frames_checked':len(zs)})
    if min(zs)<-.008 or max(zs)>.018:errors.append(prefix+': sole contact failure')
report['sole_contact']=ground
bad=[]
for o in bpy.data.collections['FH | Архитектура'].all_objects:
    if o.type!='MESH':continue
    bm=bmesh.new();bm.from_mesh(o.data)
    if any(not e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True)<=0:bad.append(o.name)
    bm.free()
report['architecture_topology_errors']=bad
if bad:errors.append('Architecture topology/normals')
s.frame_set(1)
volume=bpy.data.objects['FH | Atmospheric volume'];volume.hide_render=True
surfaces=audit(s,evaluated=True,distance=.0003);volume.hide_render=False
(OUT/'surfaces.json').write_text(json.dumps(surfaces,ensure_ascii=False,indent=2),encoding='utf-8')
report['surface_candidates']=len(surfaces['candidates'])
report['surface_pairs']=list({(f['a'],f['b']) for f in surfaces['candidates']})
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('FASHION_CITY_VERIFY '+json.dumps({k:v for k,v in report.items() if k not in ['hierarchy','surface_pairs']},ensure_ascii=False),flush=True)
if errors:raise RuntimeError('; '.join(errors))
