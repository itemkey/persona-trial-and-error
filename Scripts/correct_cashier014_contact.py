"""Match the actual 1.16 m serving ledge; preserve earlier source Actions."""
import sys,math,ast,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector,Matrix
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if s.get('tableplay014_counter_contact'):raise SystemExit('COUNTER_CONTACT_SAVED')
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();frame=s.frame_current;layers=[]
def activate(l,inside=False):
    layers.append((l,l.exclude));own=l.collection.name in {'HEIST | Occupant poses','LOCATION | 03 Casino'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
for o in bpy.data.collections['D09 | Physical table play 014'].all_objects:
    if o.name.startswith('Cashier exchange tray'):o.location.z+=.064
rig=bpy.data.objects['Heist Occupant Rig'];old=rig.animation_data.action
source=(Path(__file__).parent/'author_tableplay014_cashier.py').read_text(encoding='utf-8');tree=ast.parse(source)
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in {'update','solve'}:exec(compile(ast.get_source_segment(source,node),'<counter IK>','exec'),globals())
for key in ['CashierIdle','CashierExchange']:
    bpy.data.actions['Casino014 '+key].name+=' before counter contact'
    action=bpy.data.actions.new('Casino014 '+key);action.use_fake_user=True;rig.animation_data.action=action
    for f,amount in [(1,0),(9,.5),(19,1),(29,.5),(41,0)]:
        s.frame_set(f)
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
        for side,sign in [('l',1),('r',-1)]:solve('upperarm_'+side,'lowerarm_'+side,'hand_'+side,(sign*.20,-.30-(.18*amount if key=='CashierExchange' else 0),1.185),(sign*.55,-.12,1.3))
        for p in rig.pose.bones:
            for channel in ['location','rotation_quaternion','scale']:p.keyframe_insert(channel,frame=f,group=p.name)
rig.animation_data.action=old
for l,v in reversed(layers):l.exclude=v
s.frame_set(frame);s['tableplay014_counter_contact']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp;bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('TABLEPLAY014_COUNTER_CONTACT_SAVED')
