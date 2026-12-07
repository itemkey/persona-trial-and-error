import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'Scripts'))
import bpy,bmesh
from mathutils import Vector
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if not s.get('casino014_cashier_visibility'):
 o=bpy.data.objects['D09 · CASHIER / secure transaction window'];o.data=o.data.copy();bm=bmesh.new();bm.from_mesh(o.data);seen=set();T=o.matrix_world.copy();inv=T.inverted()
 for v in bm.verts:
  if v in seen:continue
  todo=[v];group=[];seen.add(v)
  while todo:
   a=todo.pop();group.append(a)
   for e in a.link_edges:
    b=e.other_vert(a)
    if b not in seen:todo.append(b);seen.add(b)
  pts=[T@a.co for a in group];low=min(p.z for p in pts);high=max(p.z for p in pts);minx=min(p.x for p in pts);maxx=max(p.x for p in pts)
  if -5.85<minx<-5.70 and maxx<-5.69 and 1.4<low<1.6:
   for a in group:
    p=T@a.co;p.z+=.38*max(0,(2.3-p.z)/(2.3-low));a.co=inv@p
 bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update()
 for c in bpy.data.collections['D09 | Animated dealers 013'].children:
  if c.name.startswith('Casino014'):
   for ob in c.objects:
    if ob.type=='MESH':
     for m in ob.data.materials:
      if m and m.use_nodes:
       p=m.node_tree.nodes.get('Principled BSDF')
       if p:p.inputs['Base Color'].default_value=(.012,.014,.016,1)
 for c in bpy.data.collections['D09 | Cashier 013'].children:
  if c.name.startswith('Casino014'):
   for ob in c.objects:
    if ob.type=='MESH':
     for m in ob.data.materials:
      if m and m.use_nodes:
       p=m.node_tree.nodes.get('Principled BSDF')
       if p:p.inputs['Base Color'].default_value=(.012,.014,.016,1)
 s['casino014_cashier_visibility']=True;organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASHIER014_VISIBILITY_SAVED')
