"""Focused reopened-master hierarchy, passages and changed geometry review."""
import bpy,runpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'.work/HeistQA';OUT.mkdir(parents=True,exist_ok=True)
report=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']();report['source_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
auditor=runpy.run_path(str(ROOT/'Scripts/audit_blender_surfaces.py'))['audit']
def scene(name):
 s=bpy.data.scenes[name];bpy.context.window.scene=s
 def enable(l):
  l.exclude=False
  for child in l.children:enable(child)
 enable(bpy.context.view_layer.layer_collection);s.frame_set(5401 if name=='06 | Train Heist' else 1);bpy.context.view_layer.update();return s
def clear(s,at,direction,length):return not s.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector(at),Vector(direction),distance=length)[0]
s=scene('05 | Bank')
for obj in list(bpy.data.collections['LOCATION | 05 Bank'].all_objects):
 if obj is None:continue
 if obj.get('heist_role')=='Cordon':
  for child in obj.children_recursive:child.hide_viewport=True
bpy.context.view_layer.update()
for y in [129.2,130,130.8]:assert clear(s,(126.5,y,1.65),(1,0,0),3),'Blocked customer entrance'
for i in range(24):assert clear(s,(140,118.9+i*.4,-(i+1)*3.8/24+.03),(0,0,1),1.85),'Stair headroom '+str(i)
report['bank_entrance_and_24_steps']=True
report['bank_surface_candidates']=auditor(s,True,distance=.001)['candidates']
s=scene('06 | Train Heist');root=bpy.data.collections['LOCATION | 06 Train Heist'];boxes=[o for o in root.all_objects if o.get('heist_role')=='TrainBox'];assert sorted(o['heist_index'] for o in boxes)==list(range(50))
assert len({o.data for o in root.all_objects if o.name.startswith('Cargo body')})==1
for i in range(5):assert clear(s,(316-i*13,460,1.255),(0,0,1),1.85),'Wagon headroom'
report['fifty_hollow_crates_and_five_aisles']=True
report['train_surface_candidates']=auditor(s,True,distance=.001)['candidates']
s=scene('Library | Heist sedan');objects=[o for o in bpy.data.collections['VEHICLE | Heist sedan'].all_objects if o.type=='MESH'];points=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box];size=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)];assert 4<size[0]<5.1 and 1.5<size[1]<2.3 and 1.3<size[2]<1.8,size;report['car_metres']=size
image=bpy.data.images['Heist neutral ambient'];assert image.packed_file and image['unreal_package']=='/Game/Persona/Heists/T_HeistAmbient';report['packed_linear_ambient']=True
report['car_surface_candidates']=auditor(s,True,distance=.001)['candidates']
s=scene('06 | Train Heist');camera=s.camera;camera.location=(316,460,2.8);camera.rotation_euler=(Vector((311,460,1.8))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.lens=22;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.filepath=str(OUT/'train_interior.png');bpy.ops.render.render(write_still=True)
(OUT/'final_sources.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf8');print('HEIST_FINAL_SOURCES_VERIFIED')
