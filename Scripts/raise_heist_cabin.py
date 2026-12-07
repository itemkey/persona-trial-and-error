"""Give the existing cabin human headroom; preserve all pivots and UVs."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];s=bpy.data.scenes['Library | Heist sedan'];bpy.context.window.scene=s
def enable(l):
 l.exclude=False
 for child in l.children:enable(child)
enable(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update();car=bpy.data.collections['VEHICLE | Heist sedan']
if not car.get('cabin_headroom_revision'):
 for obj in car.all_objects:
  if obj.type!='MESH' or not (obj.get('vehicle_part')=='Body' or obj.get('vehicle_part','').startswith('Door_')):continue
  transform=obj.matrix_world.copy();inverse=transform.inverted()
  for v in obj.data.vertices:
   p=transform@v.co
   if p.z>.9:p.z=.9+(p.z-.9)*1.22;v.co=inverse@p
  bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free()
 car['cabin_headroom_revision']=1
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
