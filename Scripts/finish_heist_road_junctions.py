"""Open authored kerbs around junctions, retaining road surface and pivots."""
import bpy,bmesh,runpy,math
from mathutils import Matrix,Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];count=0
routes=[('LOCATION | 05 Bank',[(0,7),(0,60),(60,60),(60,130),(120,130)],52),('LOCATION | 06 Train Heist',[(0,7),(10,7),(10,180),(160,180),(160,380),(360,380),(360,475)],9)]
for name,points,original_scale in routes:
 root=bpy.data.collections[name]
 if root.get('open_kerb_junctions_revision',0)>=2:continue
 objects=[o for o in root.all_objects if o.name.startswith('Road verge') and o.type=='MESH']
 assert len(objects)==1,objects
 obj=objects[0];assert obj.parent is None and not obj.data.uv_layers
 # The prior pipeline unioned all verges into one editable mesh. Preserve its
 # original pivot/transform; trim the individual strips inside its mesh space.
 obj.scale.x=original_scale;inverse=obj.matrix_basis.inverted();bm=bmesh.new()
 for first,last in zip(points,points[1:]):
  a,b=Vector((*first,.02)),Vector((*last,.02));delta=b-a;length=delta.length;side=Vector((-delta.y,delta.x,0)).normalized()*3.4
  for sign in [-1,1]:
   transform=Matrix.Translation((a+b)*.5+side*sign)@Matrix.Rotation(math.atan2(delta.y,delta.x),4,'Z')@Matrix.Diagonal((length-8,.22,.18,1))
   bmesh.ops.create_cube(bm,size=1,matrix=inverse@transform);count+=1
 mesh=bpy.data.meshes.new('Open junction kerbs | '+name)
 for material in obj.data.materials:mesh.materials.append(material)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();old=obj.data;obj.data=mesh
 if old.users==0:bpy.data.meshes.remove(old)
 root['open_kerb_junctions_revision']=2
assert bpy.context.window.scene.name=='Fashion | City'
runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath);print('HEIST_KERB_JUNCTIONS_OPENED',count)
