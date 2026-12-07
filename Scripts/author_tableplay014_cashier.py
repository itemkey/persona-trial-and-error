"""Cash tender meshes, standing counter actions and source contact heights."""
import sys,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from mathutils import Vector,Matrix
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if s.get('tableplay014_cash_tender'):raise SystemExit('CASH_TENDER_ALREADY_SAVED')
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();frame=s.frame_current;layers=[]
def activate(l,inside=False):
    layers.append((l,l.exclude));own=l.collection.name in {'HEIST | Occupant poses','CASINO | Gameplay resources 013'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
lib=bpy.data.collections['CASINO | Gameplay resources 013'];paper=bpy.data.materials['Tableplay | Off white'];dark=bpy.data.materials['Tableplay | Charcoal'];font=bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf',check_existing=True);font.pack()
for key,depth,caption in [('CashBill',.0002,'1'),('CashBundle',.012,'100')]:
    c=bpy.data.collections.new('Casino tableplay '+key);lib.children.link(c);c['casino_resource']=key;c['export_origin']=[0,0,0]
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);d=bpy.data.meshes.new(key);bm.to_mesh(d);bm.free()
    for v in d.vertices:v.co.x*=.14;v.co.y*=.07;v.co.z*=depth
    d.materials.append(paper);o=bpy.data.objects.new(key+' paper',d);c.objects.link(o)
    t=bpy.data.curves.new(key+' printed value','FONT');t.body=caption;t.font=font;t.size=.025;t.align_x='CENTER';t.align_y='CENTER';t.materials.append(dark);o=bpy.data.objects.new(t.name,t);c.objects.link(o);o.location=(0,0,depth/2+.0002)
# Runtime and master examples contact the felt rather than floating above it.
for o in bpy.data.collections['D09 | Physical table play 014'].all_objects:
    if 'playing rack' in o.name or 'pocket tray' in o.name:o.location.z-=.021
    elif 'betting line' in o.name:o.location.z-=.0045
    elif 'discard' in o.name:o.location.z-=.018
    elif o.name.startswith('Poker mode'):o.location.z-=.017
    elif o.name.startswith('Roulette physical'):o.location.z-=.0185
rig=bpy.data.objects['Heist Occupant Rig'];old=rig.animation_data.action
def update():bpy.context.view_layer.update()
def solve(a,b,c,target,pole):
    update();A=rig.pose.bones[a];B=rig.pose.bones[b];C=rig.pose.bones[c];target=Vector(target);pole=Vector(pole);start=A.head.copy();axis=(target-start).normalized();dist=min((target-start).length,A.length+B.length-.002);v=pole-start;side=(v-axis*v.dot(axis)).normalized();x=(A.length*A.length-B.length*B.length+dist*dist)/(2*dist);joint=start+axis*x+side*math.sqrt(max(0,A.length*A.length-x*x))
    for p,end in [(A,joint),(B,target)]:
        m=p.matrix.copy();m=p.vector.rotation_difference(end-p.head).to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;m.translation=p.head;p.matrix=m;update()
    m=C.matrix.copy();m.translation=target;C.matrix=m;update()
for key in ['CashierIdle','CashierExchange']:
    action=bpy.data.actions.new('Casino014 '+key);action.use_fake_user=True;rig.animation_data.action=action
    for f,amount in [(1,0),(9,.5),(19,1),(29,.5),(41,0)]:
        s.frame_set(f)
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
        for side,sign in [('l',1),('r',-1)]:solve('upperarm_'+side,'lowerarm_'+side,'hand_'+side,(sign*.20,-.30-(.18*amount if key=='CashierExchange' else 0),1.12),(sign*.55,-.12,1.25))
        for p in rig.pose.bones:
            for channel in ['location','rotation_quaternion','scale']:p.keyframe_insert(channel,frame=f,group=p.name)
rig.animation_data.action=old
for l,v in reversed(layers):l.exclude=v
s.frame_set(frame);s['tableplay014_cash_tender']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed externally';bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('TABLEPLAY014_CASH_TENDER_SAVED')
