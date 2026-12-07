"""Reopen-master audit and distinct eye-height functional views, without saving."""
import bpy,runpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'.work/HeistQA';OUT.mkdir(parents=True,exist_ok=True)
runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']()
assert len([o for o in bpy.data.collections['LOCATION | 06 Train Heist'].all_objects if o.get('heist_role')=='TrainBox'])==50
audit=runpy.run_path(str(ROOT/'Scripts/audit_blender_surfaces.py'))['audit'];reports=[]
def enable(l):
    l.exclude=False
    for c in l.children:enable(c)
for name in ['05 | Bank','06 | Train Heist','Library | Heist sedan']:
    s=bpy.data.scenes[name];bpy.context.window.scene=s;enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
    if name=='06 | Train Heist':s.frame_set(5401)
    r=audit(s,True,distance=.001);reports.append(r);print('AUDIT',name,len(r['candidates']),flush=True)
(OUT/'surfaces.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
views=[('05 | Bank','bank_lobby',(134,125,1.65),(143,134,1.4)),('05 | Bank','bank_vault',(140,129,-2.15),(150,132,-2.3)),('06 | Train Heist','train',(345,450,1.7),(320,460,2)),('Library | Heist sedan','car',(4,3,2.3),(0,0,.7)),('Library | Heist sedan','car_driver',(.45,.4,1.18),(2,.35,1))]
for name,filename,eye,target in views:
    s=bpy.data.scenes[name];bpy.context.window.scene=s;enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update();c=s.camera;c.location=eye;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();c.data.lens=20;c.data.clip_end=3000
    s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.resolution_x=800;s.render.resolution_y=450;s.render.resolution_percentage=100;s.render.filepath=str(OUT/(filename+'.png'));bpy.ops.render.render(write_still=True)
print('HEIST_SOURCE_VIEWS_DONE')
