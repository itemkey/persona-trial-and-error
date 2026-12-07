"""One shared editable hollow crate body for all fifty source containers."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,runpy
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1];root=bpy.data.collections['LOCATION | 06 Train Heist']
if not root.get('hollow_crates_revision'):
 bm=bmesh.new()
 boards=[((0,0,-.5+.06/.7/2),(1,1,.06/.7)),((-.5+.05/1.3/2,0,.03/.7),(.05/1.3,1,.64/.7)),((.5-.05/1.3/2,0,.03/.7),(.05/1.3,1,.64/.7)),((0,-.5+.05/.72/2,.03/.7),(1-.1/1.3,.05/.72,.64/.7)),((0,.5-.05/.72/2,.03/.7),(1-.1/1.3,.05/.72,.64/.7))]
 for at,size in boards:
  transform=Matrix.Translation(at)@Matrix.Diagonal((*size,1));bmesh.ops.create_cube(bm,size=1,matrix=transform)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));mesh=bpy.data.meshes.new('Shared editable hollow cargo crate');bm.to_mesh(mesh);bm.free();mesh.materials.append(bpy.data.materials['M_Heist_Steel'])
 count=0
 for obj in root.all_objects:
  if obj.name.startswith('Cargo body') and obj.type=='MESH':obj.data=mesh;count+=1
 assert count==50;root['hollow_crates_revision']=1
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
