"""Clear copied deform indices before assigning the canonical source skin."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];s=bpy.data.scenes['Library | Heist occupants'];bpy.context.window.scene=s
mapping={'Root':'root','Bone.005':'pelvis','Bone.006':'spine_01','Bone.007':'spine_02','Bone.011':'head','Bone.008.L':'clavicle_l','Bone.009.L':'upperarm_l','Bone.010.L':'lowerarm_l','Bone.012.L':'hand_l','Bone.008.R':'clavicle_r','Bone.009.R':'upperarm_r','Bone.010.R':'lowerarm_r','Bone.012.R':'hand_r','Bone.001.L':'thigh_l','Bone.002.L':'calf_l','Bone.003.L.001':'foot_l','Bone.001.R':'thigh_r','Bone.002.R':'calf_r','Bone.003.R.001':'foot_r'}
for oldname in ['Body.007','Head.007']:
 old=bpy.data.objects[oldname];obj=bpy.data.objects['Heist seated '+oldname];bm=bmesh.new();bm.from_mesh(obj.data);layer=bm.verts.layers.deform.active
 if layer:
  for v in bm.verts:v[layer].clear()
 bm.to_mesh(obj.data);bm.free();obj.vertex_groups.clear()
 if oldname.startswith('Head'):obj.vertex_groups.new(name='head').add(list(range(len(obj.data.vertices))),1,'REPLACE')
 else:
  names={g.index:g.name for g in old.vertex_groups}
  for new in mapping.values():obj.vertex_groups.new(name=new)
  for vertex in old.data.vertices:
   for weight in vertex.groups:
    if names[weight.group] in mapping:obj.vertex_groups[mapping[names[weight.group]]].add([vertex.index],weight.weight,'REPLACE')
 obj['canonical_skin_verified']=True
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER));print('HEIST_OCCUPANT_SKIN_FIXED')
