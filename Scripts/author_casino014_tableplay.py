"""Editable table interaction kit and seated hand actions in the sole master."""
import sys,math,shutil,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from mathutils import Vector,Matrix
from persona_paths import require_master,MASTER,BLENDER_PROJECT,organize_master
require_master();s=bpy.context.scene
if s.get('casino014_tableplay'):raise SystemExit('TABLEPLAY_ALREADY_SAVED')
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();backup=BLENDER_PROJECT/'Backups/persona_01.before_tableplay014.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
frame=s.frame_current;layers=[]
def activate(l,inside=False):
    layers.append((l,l.exclude));own=l.collection.name in {'CASINO | Gameplay resources 013','HEIST | Occupant poses'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
library=bpy.data.collections['CASINO | Gameplay resources 013'];font=bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf',check_existing=True);font.pack()
def material(name,c):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.85;return m
dark=material('Tableplay | Charcoal',(.025,.028,.03));paper=material('Tableplay | Off white',(.8,.81,.79));metal=material('Tableplay | Metal',(.13,.15,.16))
def group(key):
    c=bpy.data.collections.new('Casino tableplay '+key);library.children.link(c);c['casino_resource']=key;c['export_origin']=[0,0,0];return c
def box(c,name,at,size,m):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);d=bpy.data.meshes.new(name);bm.to_mesh(d);bm.free()
    for v in d.vertices:
        for i in range(3):v.co[i]*=size[i]
    d.materials.append(m);o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at;return o
def text(c,name,body,at,size,m=paper):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.font=font;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.materials.append(m);o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at
def cylinder(c,name,r,h,m):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=48,radius1=r,radius2=r,depth=h);d=bpy.data.meshes.new(name);bm.to_mesh(d);bm.free();d.materials.append(m);o=bpy.data.objects.new(name,d);c.objects.link(o)
for value in [1,5,25,100]:
    c=group('Chip_'+str(value));cylinder(c,'Chip %d body'%value,.02,.003,metal if value in [5,100] else dark)
    text(c,'Chip %d engraved denomination'%value,str(value),(0,0,.0017),.012)
    for i in range(8):
        a=i*math.tau/8;o=box(c,'Chip rim inset',(math.cos(a)*.018,math.sin(a)*.018,.0018),(.004,.003,.0003),paper);o.rotation_euler.z=a
for key,width,depth in [('InventoryTray',.24,.12),('PlayingRack',.24,.10),('Muck',.18,.13),('CashTray',.34,.22)]:
    c=group(key);box(c,key+' base',(0,0,0),(width,depth,.006),dark)
    for x in [-width/2,width/2]:box(c,key+' side',(x,0,.006),(.006,depth,.012),metal)
    box(c,key+' back',(0,depth/2,.006),(width,.006,.012),metal)
for key,title,diagram in [('ModeHoldem','ХОЛДЕМ','2 + 5'),('ModeDraw','5 КАРТ','5 → 5')]:
    c=group(key);box(c,key+' paper',(0,0,0),(.105,.075,.002),paper);text(c,key+' title',title,(0,.018,.0012),.010,dark);text(c,key+' diagram',diagram,(0,-.013,.0012),.020,dark)
c=group('DealerButton');cylinder(c,'Button disc',.025,.006,paper);text(c,'Button letter','D',(0,0,.0032),.03,dark)
c=group('BetLine');box(c,'Bet line',(0,0,0),(.44,.004,.001),paper)
c=group('BetSpot');cylinder(c,'Bet spot',.016,.001,paper)
c=group('RouletteLayout');box(c,'Roulette felt',(0,0,0),(.95,.50,.002),dark)
for n in range(37):
    x=-.40+(n-1)//3*.069 if n else -.47;y=(1-(n-1)%3)*.10 if n else 0
    text(c,'Roulette number '+str(n),str(n),(x,y,.0015),.035)
for i,caption in enumerate(['КРАСНОЕ','ЧЁРНОЕ','ЧЁТ','НЕЧЁТ']):text(c,'Roulette field '+caption,caption,(-.30+i*.19,-.19,.0015),.022)
# New Actions are independent from the dealer and library poses.
rig=bpy.data.objects['Heist Occupant Rig'];saved_action=rig.animation_data.action
for name in ['PlayerReach','PlayerPeek','PlayerTap','PlayerStand','PlayerThrow']:
    base=bpy.data.actions['Heist Seated'].copy();base.name='Casino014 '+name;base.use_fake_user=True;rig.animation_data.action=base
    for f,amount in [(1,0),(9,.65),(19,1),(29,.65),(41,0)]:
        s.frame_set(f);bpy.context.view_layer.update()
        for side,sign in [('r',-1),('l',1)]:
            if side=='l' and name not in {'PlayerPeek','PlayerStand'}:continue
            for bone,angle in [('upperarm_',-.18),('lowerarm_',-.42),('hand_',.12)]:
                p=rig.pose.bones[bone+side];p.rotation_mode='QUATERNION';q=p.rotation_quaternion.copy();from mathutils import Quaternion;p.rotation_quaternion=q@Quaternion((1,0,0),angle*amount)
                if name=='PlayerStand' and bone=='hand_':p.rotation_quaternion=q@Quaternion((0,0,1),sign*.5*amount)
                p.keyframe_insert('rotation_quaternion',frame=f,group=p.name)
rig.animation_data.action=saved_action
for l,v in reversed(layers):l.exclude=v
s.frame_set(frame);s['casino014_tableplay']=True;organize_master()
assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed externally during authoring; refusing overwrite'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASINO014_TABLEPLAY_SAVED')
