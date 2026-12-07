"""Align the saved driving pose with the existing hand/control markers."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
import bpy
from mathutils import Matrix,Vector
require_master();s=bpy.context.scene
if s.get('driving013_controls_aligned'):raise SystemExit(0)
previous=[]
def activate(l,inside=False):
    previous.append((l,l.exclude));own=l.name=='HEIST | Occupant poses';sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
rig=bpy.data.objects['Heist Occupant Rig'];old=bpy.data.actions['Heist Driving'];rig.animation_data.action=old;s.frame_set(1);bpy.context.view_layer.update();basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
old.name='Heist Driving before controls alignment 013';action=bpy.data.actions.new('Heist Driving');action.use_fake_user=True;rig.animation_data.action=action
for b in rig.pose.bones:b.matrix_basis=basis[b.name];b.rotation_mode='QUATERNION'
bpy.context.view_layer.update();spine=rig.pose.bones['spine_01'];pivot=rig.pose.bones['pelvis'].head.copy();spine.matrix=Matrix.Translation(pivot)@Matrix.Rotation(.12,4,'X')@Matrix.Translation(-pivot)@spine.matrix;bpy.context.view_layer.update()
def solve(side,sign):
    A=rig.pose.bones['upperarm_'+side];B=rig.pose.bones['lowerarm_'+side];C=rig.pose.bones['hand_'+side];start=A.head.copy();target=Vector((sign*.16,-.60,1.0));pole=Vector((sign*.55,-.15,1.0));delta=target-start;axis=delta.normalized();dist=min(delta.length,A.length+B.length-.002);target=start+axis*dist;v=pole-start;sidevec=(v-axis*v.dot(axis)).normalized();x=(A.length*A.length-B.length*B.length+dist*dist)/(2*dist);joint=start+axis*x+sidevec*math.sqrt(max(0,A.length*A.length-x*x))
    for p,end in [(A,joint),(B,target)]:
        m=p.matrix.copy();m=p.vector.rotation_difference(end-p.head).to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;m.translation=p.head;p.matrix=m;bpy.context.view_layer.update()
    m=C.matrix.copy();m.translation=B.tail;C.matrix=m;bpy.context.view_layer.update()
for side,sign in [('l',1),('r',-1)]:solve(side,sign)
for b in rig.pose.bones:
    for f in [1,31]:
        for channel in ['location','rotation_quaternion','scale']:b.keyframe_insert(channel,frame=f,group=b.name)
for o in bpy.data.collections['VEHICLE | Heist sedan'].all_objects:
    if o.get('vehicle_marker')=='Camera':o.location.z=1.27
s['driving013_controls_aligned']=True
for l,exclude in reversed(previous):l.exclude=exclude
organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False);print('DRIVING013_SOURCE_ALIGNED')
