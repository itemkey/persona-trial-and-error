"""Correct the serving opening using evaluated world transforms and clear the aisle."""
import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if s.get('tableplay014_world_clearance'):raise SystemExit('TABLEPLAY_CLEARANCE_ALREADY_SAVED')
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();frame=s.frame_current;layers=[]
def activate(l,inside=False):
    layers.append((l,l.exclude));own=l.collection.name=='LOCATION | 03 Casino';sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update()
for o in list(bpy.data.collections['LOCATION | 03 Casino'].all_objects):
    if o and 'audit' in o.name.casefold():o['source_only']=True;o.hide_render=True
o=bpy.data.objects['D09 · CASHIER / secure transaction window'];o.data=o.data.copy();bm=bmesh.new();bm.from_mesh(o.data);seen=set();T=o.matrix_world.copy();inv=T.inverted();changed=0
for v in bm.verts:
    if v in seen:continue
    todo=[v];group=[];seen.add(v)
    while todo:
        a=todo.pop();group.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b not in seen:todo.append(b);seen.add(b)
    pts=[T@a.co for a in group];low=min(p.z for p in pts);minx=min(p.x for p in pts);maxx=max(p.x for p in pts)
    if -5.85<minx<-5.70 and maxx<-5.69 and 1.4<low<1.6:
        for a in group:
            p=T@a.co;p.z+=(1.88-low)*max(0,(2.3-p.z)/(2.3-low));a.co=inv@p
        changed+=1
bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update()
for l,v in reversed(layers):l.exclude=v
s.frame_set(frame);s['tableplay014_world_clearance']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp;bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('TABLEPLAY014_CLEARANCE_SAVED',changed,'serving bars raised')
