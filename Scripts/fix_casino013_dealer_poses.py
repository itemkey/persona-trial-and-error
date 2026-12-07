"""Bake hand targets on the canonical source rig; preserve the old clips."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
import bpy
from mathutils import Vector,Matrix
require_master();s=bpy.context.scene
if s.get('casino013_ik_baked'):raise SystemExit(0)
root=bpy.data.collections['LOCATION | 03 Casino']
previous=[]
def remember(l):
    previous.append((l,l.exclude))
    for child in l.children:remember(child)
remember(bpy.context.view_layer.layer_collection)
def activate(l,inside=False):
    own=l.collection==root;sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
rig=bpy.data.objects['Casino013 Dealer Rig Cards'];rig.animation_data_clear()
def update():bpy.context.view_layer.update()
def solve(a,b,c,target,pole):
    update();A=rig.pose.bones[a];B=rig.pose.bones[b];C=rig.pose.bones[c];target=Vector(target);pole=Vector(pole);start=A.head.copy();d=target-start;dist=min(d.length,A.length+B.length-.002);axis=d.normalized();v=pole-start;side=(v-axis*v.dot(axis)).normalized();x=(A.length*A.length-B.length*B.length+dist*dist)/(2*dist);joint=start+axis*x+side*math.sqrt(max(0,A.length*A.length-x*x))
    for p,end in [(A,joint),(B,target)]:
        m=p.matrix.copy();m=p.vector.rotation_difference(end-p.head).to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;m.translation=p.head;p.matrix=m;update()
    m=C.matrix.copy();m.translation=target;C.matrix=m;update()
for name in ['Idle','Deal','Collect','Reveal','PushChips','Shuffle','RollDice','SpinWheel']:
    old=bpy.data.actions.get('Casino013 '+name)
    if old:old.name+=' before hand-target bake'
    action=bpy.data.actions.new('Casino013 '+name);action.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=action
    for f,amount in [(1,0),(9,.5),(19,1),(29,.5),(41,0)]:
        s.frame_set(f)
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
        update()
        for side,sign in [('l',1),('r',-1)]:
            reach=.22 if name=='Idle' else .22+amount*.3
            height=.88 if name=='Idle' else .88+amount*(.10 if name in ['Deal','PushChips','Collect'] else .22)
            solve('upperarm_'+side,'lowerarm_'+side,'hand_'+side,(sign*(.26-amount*.08),-reach,height),(sign*.58,-.12,1.04))
        for p in rig.pose.bones:
            for channel in ['location','rotation_quaternion','scale']:p.keyframe_insert(channel,frame=f,group=p.name)
for o in root.all_objects:
    if o.type=='ARMATURE' and o.name.startswith('Casino013 Dealer Rig'):
        o.animation_data_create();o.animation_data.action=bpy.data.actions['Casino013 Idle']
# The old roulette plinth was a static showcase; the four new stations replace it.
for o in list(root.all_objects):
    if o.name.startswith('D09 ·') and any(w in o.name.lower() for w in ['roulette','gaming table','betting','poker table']):o['source_only']=True;o.hide_render=True
s['casino013_ik_baked']=True
for layer,value in reversed(previous):layer.exclude=value
organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False);print('CASINO013_IK_SAVED')
