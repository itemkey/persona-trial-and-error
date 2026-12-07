"""Physical warehouse blocks, loading fronts and four bank parking bays."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def box(name,at,size,collection,material):
 bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free();mesh.materials.append(bpy.data.materials[material]);obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj);obj.location=at;obj.scale=size;return obj
for rootname,blocks in [('LOCATION | 05 Bank',[(30,30,52,52,14),(90,95,52,62,14)]),('LOCATION | 06 Train Heist',[(85,93,142,166,18),(260,280,192,192,18)])]:
 root=bpy.data.collections[rootname]
 if root.get('district_revision'):continue
 collection=bpy.data.collections.new(('B05' if '05 Bank' in rootname else 'T06')+' | Warehouse blocks');root.children.link(collection)
 for i,(x,y,sx,sy,h) in enumerate(blocks):
  box('Closed industrial warehouse '+str(i),(x,y,h/2),(sx,sy,h),collection,'M_Heist_Stone')
  box('Warehouse closed loading front '+str(i),(x,y+sy/2+.04,2.2),(6,.06,4.4),collection,'M_Heist_Graphite')
 if '05 Bank' in rootname:
  for y in [118,123,138,143]:
   for side in [-1,1]:box('Parking side line',(122,y+side*1.1,.025),(5,.06,.02),collection,'M_Heist_Chalk')
   box('Parking end line',(124.5,y,.025),(.06,2.2,.02),collection,'M_Heist_Chalk')
 root['district_revision']=1
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
