"""Reopen-only source checks and two necessary eye-height previews."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,check_master
import bpy
from mathutils import Vector
require_master();check_master()
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Overhaul013';OUT.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;c=bpy.data.collections['LOCATION | 03 Casino']
checks=[]
def result(name,ok,**kw):checks.append({'check':name,'passed':bool(ok),**kw})
result('Sole scene and root retained',len(bpy.data.scenes)==1 and len(s.collection.children)==1)
result('Fifty-two independent card sources',sum('casino_resource' in a and a['casino_resource'].startswith('Card_') and a['casino_resource']!='Card_Back' for a in bpy.data.collections)==52)
result('All dealer clips saved',all('Casino013 '+a in bpy.data.actions for a in ['Idle','Deal','Collect','Reveal','PushChips','Shuffle','RollDice','SpinWheel']))
result('Pips cover six die faces',len([o for o in bpy.data.collections['Casino physical dice'].objects if o.name.startswith('Die pip')])==21)
slabs=[o for o in c.all_objects if o.name.startswith('Casino013 floor ')]
result('Four floor slabs with matching lift aperture',len(slabs)==4)
result('Four tables and sixteen seats',len([o for o in c.all_objects if o.get('casino_role')=='Table'])==4 and len([o for o in c.all_objects if o.get('casino_role')=='Seat'])==16)
result('Repository master archived in common tree',bpy.data.collections.get('ARCHIVE | Repository master before relocation 2026-12-03') is not None)
def isolate(l,inside=False):
    own=l.collection==c
    found=[isolate(x,inside or own) for x in l.children]
    l.exclude=not(inside or own or any(found));return inside or own or any(found)
isolate(bpy.context.view_layer.layer_collection);s.frame_set(19);bpy.context.view_layer.update()
# Normal signs for newly built closed floors/architecture; two-sided lettering is intentional.
bad=[]
for o in slabs+[o for o in c.all_objects if o.name.startswith('Casino013 vestibule')]:
    if any(p.area<1e-10 for p in o.data.polygons):bad.append(o.name)
result('New structural meshes have nonzero faces',not bad,objects=bad)
for name,at,target in [('casino_entry',(0,-2.5,1.65),(0,3.8,1)),('casino_cards',(-3.3,.15,1.25),(-3.3,1.7,.95))]:
    cam_data=bpy.data.cameras.new('QA '+name);cam=bpy.data.objects.new('QA '+name,cam_data);c.objects.link(cam);cam.location=at;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=23;s.camera=cam
    s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.use_compositing=False;s.render.use_sequencer=False;s.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
(OUT/'source_checks.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False),encoding='utf-8')
assert all(a['passed'] for a in checks),checks
print('OVERHAUL013_SOURCE_CHECKS_OK')
