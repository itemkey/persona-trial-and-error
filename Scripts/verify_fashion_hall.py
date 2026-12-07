"""Read-only validation after reopening the saved master."""
import bpy
import bmesh
import json
import sys
import math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Artifacts/FashionHall'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
from author_fashion_hall import original_snapshot, mesh_bounds
from audit_blender_surfaces import audit

report={'hierarchy':hierarchy.check(),'errors':[]}
errors=report['errors']
baseline=json.loads((OUT/'original_data.json').read_text(encoding='utf-8'))
current=original_snapshot(baseline.keys())
changed=[n for n in baseline if current[n]!=baseline[n]]
report['changed_original_objects']=changed
if changed:errors.append('Original authored objects changed')
s=bpy.data.scenes['Fashion | Hall'];bpy.context.window.scene=s;s.frame_set(1)
assert (s.frame_start,s.frame_end,s.render.fps)==(1,600,30)
assert (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
source=bpy.data.collections['ANGEL']
roots=[bpy.data.objects['FH Angel '+chr(65+i)+' | Path'] for i in range(7)]
rigs=[bpy.data.objects['FH Angel '+chr(65+i)+' | Rig'] for i in range(7)]
all_copies=[source]+[bpy.data.collections['FH Angel '+chr(65+i)] for i in range(7)]
seen_data=set();seen_keys=set();seen_materials=set();seen_groups=set()
report['independent_characters']=[]
for col in [bpy.data.collections['PERSONA']]+all_copies:
    own=set(col.all_objects)
    meshes=[o for o in own if o.type=='MESH' and not o.hide_render]
    rig=next(o for o in own if o.type=='ARMATURE')
    data={o.data for o in own if o.data}
    keys={o.data.shape_keys for o in meshes if o.data.shape_keys}
    mats={m for o in meshes for m in o.data.materials if m}
    groups={m.node_group for o in meshes for m in o.modifiers if m.type=='NODES' and m.node_group}
    if seen_data & data or seen_keys & keys or seen_materials & mats or seen_groups & groups:
        errors.append(col.name+': shared editable asset data')
    seen_data|=data;seen_keys|=keys;seen_materials|=mats;seen_groups|=groups
    for obj in own:
        for m in obj.modifiers:
            if m.type=='ARMATURE' and m.object != rig:errors.append(obj.name+': external rig')
        if obj.type=='MESH' and obj.data.shape_keys and obj.data.shape_keys.animation_data:
            for f in obj.data.shape_keys.animation_data.drivers:
                for v in f.driver.variables:
                    for t in v.targets:
                        if t.id and isinstance(t.id,bpy.types.Object) and t.id not in own:
                            errors.append(obj.name+': external corrective driver')
    for pb in rig.pose.bones:
        for c in pb.constraints:
            for prop in ['target','pole_target']:
                if hasattr(c,prop) and getattr(c,prop) and getattr(c,prop) not in own:
                    errors.append(rig.name+': external IK dependency')
        if pb.custom_shape and pb.custom_shape not in own:errors.append(rig.name+': external custom shape')
    report['independent_characters'].append(col.name)

# Continuous path/stance validation, including all animated frames.
last={};max_drift=0;min_separation=100;path_hits=[]
solids=[]
for o in bpy.data.collections['FH | Архитектура'].objects:
    if any(k in o.name for k in ['pier','Foreground wall','Right perimeter','Rear enclosure']):
        pts=[o.matrix_world@Vector(v) for v in o.bound_box]
        solids.append((o.name,[min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]))
for frame in range(1,601):
    s.frame_set(frame)
    for i,(root,rig) in enumerate(zip(roots,rigs)):
        p=root.matrix_world.translation
        if not (-23<p.x<23 and -5<p.y<65):path_hits.append((frame,root.name,'perimeter'))
        for name,lo,hi in solids:
            if lo[0]-.32<p.x<hi[0]+.32 and lo[1]-.32<p.y<hi[1]+.32:
                path_hits.append((frame,root.name,name))
        for side,offset in [('L',0),('R',.5)]:
            phase=((frame-1+root['phase_frames'])/root['cycle_frames']+offset)%1
            foot=rig.matrix_world@rig.pose.bones['Bone.004.'+side].head
            key=(i,side)
            planted=.05<phase<root['stance_fraction']-.05
            if planted and key in last and last[key][1]:
                max_drift=max(max_drift,(foot-last[key][0]).length)
            last[key]=(foot,planted)
    for i,a in enumerate(roots):
        for b in roots[i+1:]:min_separation=min(min_separation,(a.location-b.location).xy.length)
report['motion']={'frames_checked':600,'maximum_planted_target_drift_per_frame_m':max_drift,
                  'minimum_character_separation_m':min_separation,'route_collision_count':len(path_hits),'route_collisions':path_hits[:10]}
if max_drift>.004:errors.append('Foot target slides during planted stance')
if min_separation<.7:errors.append('Characters pass too close')
if path_hits:errors.append('Character route intersects architecture')

contact=[]
for frame in [1,8,15,23,29,36,43,50]:
    s.frame_set(frame)
    deps=bpy.context.evaluated_depsgraph_get()
    body=bpy.data.objects['FH Angel A | Body'];head=bpy.data.objects['FH Angel A | Head']
    blo,bhi=mesh_bounds([body],deps);hlo,hhi=mesh_bounds([head],deps)
    contact.append({'frame':frame,'body_ground':blo[2],'body_top':bhi[2],'head_bottom':hlo[2],'head_top':hhi[2]})
    if blo[2]<-.025 or blo[2]>.035:errors.append(f'Frame {frame}: floating or penetrating foot')
    if hlo[2]-bhi[2]>.10:errors.append(f'Frame {frame}: detached head')
report['contact_samples']=contact

s.frame_set(1)
bad_geometry=[]
for obj in bpy.data.collections['FH | Архитектура'].objects:
    bm=bmesh.new();bm.from_mesh(obj.data)
    if any(not e.is_manifold for e in bm.edges):bad_geometry.append((obj.name,'non-manifold architecture'))
    if bm.calc_volume(signed=True)<=0:bad_geometry.append((obj.name,'non-positive signed volume'))
    bm.free()
report['architecture_geometry_errors']=bad_geometry
if bad_geometry:errors.append('Architecture topology/normals error')
volume=bpy.data.objects['FH | Atmospheric volume'];volume.hide_render=True
surfaces=audit(s,evaluated=True,distance=.0003)
volume.hide_render=False
(OUT/'surfaces.json').write_text(json.dumps(surfaces,ensure_ascii=False,indent=2),encoding='utf-8')
report['surface_candidates']=len(surfaces['candidates'])
report['surface_pairs']=list({(f['a'],f['b']) for f in surfaces['candidates']})[:40]
report['reference_packed']=bool(bpy.data.images['FH | Clothing reference'].packed_file)
report['scene_objects']=len(s.objects)
report['camera_lens_mm']=s.camera.data.lens
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('FASHION_VERIFY '+json.dumps({k:v for k,v in report.items() if k not in ['hierarchy','surface_pairs']},ensure_ascii=False),flush=True)
if errors:raise RuntimeError('; '.join(errors))
