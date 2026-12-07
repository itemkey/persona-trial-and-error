"""Local source edits for physical casino and safe arrival; single-scene master."""
import sys,math,json,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import MASTER,BLENDER_PROJECT,require_master,check_master,organize_master
import bpy,bmesh
from mathutils import Vector,Matrix
require_master()
SCENE=bpy.context.scene
if SCENE.get('persona_overhaul013_sources'):
    print('OVERHAUL013_SOURCES_ALREADY_SAVED');sys.exit(0)
backup=BLENDER_PROJECT/'Backups/persona_01.before_overhaul013.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
frame=SCENE.frame_current
layers=[]
def activate(layer):
    layers.append((layer,layer.exclude));layer.exclude=False
    for c in layer.children:activate(c)
activate(bpy.context.view_layer.layer_collection)
SCENE.frame_set(1);bpy.context.view_layer.update()

def coll(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def material(name,color,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.65;p.inputs['Metallic'].default_value=metal
    return m
white=material('Casino013 | Paper and lettering',(.72,.72,.69))
black=material('Casino013 | Charcoal',(.025,.028,.03))
felt=material('Casino013 | Quiet felt',(.07,.08,.08))
steel=material('Casino013 | Steel',(.11,.12,.13),.65)
red=material('Casino013 | Red suit',(.32,.035,.035))
concrete=material('Casino013 | Arrival concrete',(.23,.24,.25))
def mesh_obj(name,verts,faces,parent,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(mat)
    o=bpy.data.objects.new(name,me);parent.objects.link(o);return o
def box(name,at,size,parent,mat):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    o=bpy.data.objects.new(name,me);parent.objects.link(o);o.location=at
    for v in me.vertices:v.co*=Vector(size)
    me.materials.append(mat);return o
def cylinder(name,at,radius,depth,parent,mat,segments=32):
    verts=[]
    for z in [-depth/2,depth/2]:
        verts.extend((radius*math.cos(2*math.pi*i/segments),radius*math.sin(2*math.pi*i/segments),z) for i in range(segments))
    faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]+[(i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments)]
    o=mesh_obj(name,verts,faces,parent,mat);o.location=at;return o
font=bpy.data.fonts.load('C:/Windows/Fonts/arial.ttf',check_existing=True);font.pack()
def label(name,value,at,size,parent,mat=white):
    d=bpy.data.curves.new(name,'FONT');d.body=value;d.size=size;d.font=font;d.align_x='CENTER';d.materials.append(mat)
    o=bpy.data.objects.new(name,d);parent.objects.link(o);o.location=at;return o
def marker(name,at,parent,role,**props):
    o=bpy.data.objects.new(name,None);parent.objects.link(o);o.location=at;o.empty_display_type='ARROWS';o.empty_display_size=.12;o['casino_role']=role
    for k,v in props.items():o[k]=v
    return o

root=bpy.data.collections['LOCATION | 03 Casino']
# Keep the old source objects editable but exclude superseded geometry.
for o in list(root.all_objects):
    if not o:continue
    if any(s in o.name for s in ['Floor / radial gaming enclosure','Chip tray /','Playing card /','Card shoe and discard rack','Dealer table /','Player chair','House chair']):
        o['source_only']=True;o.hide_render=True
    if o.type=='MESH' and any(s in o.name for s in ['HUB lift control','HUB_Lift_Button']):o['source_only']=True
for c in root.children:
    if c.name=='D09 | Dealer | posed PERSONA reference':
        for o in list(c.all_objects):o.hide_render=True;o['source_only']=True
arrival=coll('D09 | Physical arrival vestibule 013',root)
# Four supported slabs surround the exact shared-platform aperture.
for n,at,size in [
 ('south',(0,-9.325,-.1),(15.2,.95,.2)),('north',(0,3.325,-.1),(15.2,12.95,.2)),
 ('west',(-5.225,-6,-.1),(4.75,5.7,.2)),('east',(5.225,-6,-.1),(4.75,5.7,.2))]:box('Casino013 floor '+n,at,size,arrival,concrete)
for n,at,size in [('left',(-3.05,-6,1.6),(.2,6.1,3.2)),('right',(3.05,-6,1.6),(.2,6.1,3.2)),('rear',(0,-9.1,1.6),(6.3,.2,3.2)),('entry left',(-2.475,-2.95,1.6),(1.35,.2,3.2)),('entry right',(2.475,-2.95,1.6),(1.35,.2,3.2)),('entry lintel',(0,-2.95,3.05),(3.6,.2,.3))]:box('Casino013 vestibule '+n,at,size,arrival,concrete)

tables=coll('D09 | Physical gaming tables 013',root)
template=bpy.data.objects.get('D09 · Player chair')
definitions=[('Cards',(-3.3,1.5,0)),('Dice',(3.4,1.5,0)),('Roulette',(-3.3,6.1,0)),('Russian',(3.4,6.1,0))]
for index,(kind,at) in enumerate(definitions):
    x,y,z=at;group=coll('Casino013 | '+kind,tables)
    box(kind+' table support',(x,y,.37),(2.65,1.2,.7),group,black)
    box(kind+' table surface',(x,y,.76),(3.5,1.65,.12),group,felt)
    table=marker('Casino013 '+kind,at,group,'Table',table_index=index,table_kind=kind)
    for seat,(dx,dy,yaw) in enumerate([(-1.1,-1.27,0),(1.1,-1.27,0),(-2.0,.2,-math.pi/2),(2.0,.2,math.pi/2)]):
        p=marker(kind+' seat '+str(seat),(x+dx,y+dy,.56),group,'Seat',table_index=index,seat=seat);p.rotation_euler.z=yaw
        if template:
            chair=template.copy();chair.data=template.data.copy();group.objects.link(chair);chair.name=kind+' editable chair '+str(seat);chair.location=(x+dx,y+dy,.535);chair.rotation_euler=(0,0,yaw);chair.hide_render=False;chair['source_only']=False
        button=box(kind+' ready switch '+str(seat),(x+dx*.7,y+dy*.5,.833),(.15,.1,.025),group,steel);button['casino_dynamic']=True
    marker(kind+' dealer',(x,y+.98,0),group,'Dealer',table_index=index)
    marker(kind+' deck',(x+.45,y+.55,.84),group,'Deck',table_index=index)
    marker(kind+' board',(x,y,.84),group,'Board',table_index=index)
    if kind=='Roulette':
        cylinder('Casino013 editable wheel',(x-.7,y,.86),.47,.07,group,steel)
        for n in range(37):
            a=n*2*math.pi/37;label('Roulette pocket '+str(n),str(n),(x-.7+.36*math.cos(a),y+.36*math.sin(a),.9),.035,group)
    if kind=='Dice':
        for side in [-1,1]:box('Dice table rim '+str(side),(x+side*1.72,y,.9),(.06,1.7,.18),group,steel)

cash=coll('D09 | Cashier 013',root)
box('Casino013 cash counter',(5.9,-1.1,.55),(1.5,1.3,1.1),cash,steel)
marker('Casino013 cashier',(5.9,-1.1,1.1),cash,'Cashier')
title=label('Casino013 cash sign','КАССА',(5.9,-1.09,1.55),.18,cash);title.rotation_euler.x=math.pi/2

library=coll('CASINO | Gameplay resources 013',bpy.data.collections['07 | Библиотека игровых ресурсов'])
cards=coll('CASINO | Editable cards 013',library)
suits=['♠','♥','♦','♣']
for card in range(52):
    x=(card%13)*.11;y=(card//13)*.15
    g=coll('Casino Card %02d'%card,cards);g['casino_resource']='Card_%02d'%card
    box('Card %02d paper'%card,(x,y,0),(.063,.088,.0014),g,white)
    value=card%13+2;rank=str(value) if value<=10 else {11:'J',12:'Q',13:'K',14:'A'}[value]
    text=label('Card %02d face'%card,rank+suits[card//13],(x,y-.006,.0016),.016,g,red if card//13 in [1,2] else black)
    g['export_origin']=[x,y,0]
back=coll('Casino Card Back',cards);back['casino_resource']='Card_Back';back['export_origin']=[0,0,0]
box('Card back paper',(0,0,0),(.063,.088,.0014),back,white);box('Card back inset',(0,0,.0016),(.055,.080,.0005),back,black)
chip=coll('Casino physical chips',library);chip['casino_resource']='Chip';chip['export_origin']=[0,0,0]
cylinder('Casino editable chip',(0,0,.0015),.019,.003,chip,white,24)
cylinder('Casino chip centre',(0,0,.0036),.012,.0006,chip,black,24)
dice=coll('Casino physical dice',library);dice['casino_resource']='Die';dice['export_origin']=[0,0,0]
box('Casino editable die',(0,0,.014),(.028,.028,.028),dice,white)
for side in range(1,7):
    for i in range(side):
        # Source pip samples are editable; export keeps them as actual relief.
        pip=cylinder('Die pip %d %d'%(side,i),((i%3-1)*.006,(i//3-.5)*.006,.0286),.0014,.0005,dice,black,12)
        pip['face_value']=side

# Independent source character and arm animation. Existing metric rig is reused.
people=coll('D09 | Animated dealers 013',root)
src=bpy.data.objects['Heist Occupant Rig']
for index,(kind,at) in enumerate(definitions):
    g=coll('Casino013 dealer '+kind,people);rig=src.copy();rig.data=src.data.copy();g.objects.link(rig);rig.name='Casino013 Dealer Rig '+kind;rig.animation_data_clear();rig.location=(at[0],at[1]+1.0,0);rig.rotation_euler=(0,0,0);rig['casino_dynamic']=True;rig['casino_table']=index
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    for child in src.children:
        ob=child.copy();ob.data=child.data.copy();g.objects.link(ob);ob.name='Casino013 '+kind+' '+child.name;ob.parent=rig;ob.matrix_parent_inverse=Matrix.Identity(4);ob.location=(0,0,0);ob.rotation_euler=(0,0,0);ob['casino_dynamic']=True
        for mod in ob.modifiers:
            if mod.type=='ARMATURE':mod.object=rig
    if index==0:
        for action_name in ['Idle','Deal','Collect','Reveal','PushChips','Shuffle','RollDice','SpinWheel']:
            action=bpy.data.actions.new('Casino013 '+action_name);rig.animation_data_create();rig.animation_data.action=action
            for f,reach,height in [(1,.1,.0),(9,.35,.15),(19,.75,.03),(29,.55,.08),(41,.1,.0)]:
                for side,sign in [('l',1),('r',-1)]:
                    upper=rig.pose.bones['upperarm_'+side];lower=rig.pose.bones['lowerarm_'+side]
                    upper.rotation_mode=lower.rotation_mode='XYZ'
                    strength=.06 if action_name=='Idle' else .7 if action_name=='Shuffle' else 1
                    upper.rotation_euler=(strength*(.15+height),sign*strength*reach*.55,sign*.55)
                    lower.rotation_euler=(strength*reach*.45,0,sign*strength*reach*.65)
                    for bone in [upper,lower]:bone.keyframe_insert('rotation_euler',frame=f,group=bone.name)
            action.use_fake_user=True
        rig.animation_data.action=bpy.data.actions['Casino013 Idle']
    else:rig.animation_data_create();rig.animation_data.action=bpy.data.actions['Casino013 Idle']

# Isolate material/mesh data by gameplay root in one pass, preserving appearance.
mat_users={};data_users={}
for o in bpy.data.objects:
    if o.data:data_users.setdefault(o.data,set()).add(o)
    if hasattr(o.data,'materials'):
        for m in o.data.materials:
            if m:mat_users.setdefault(m,set()).add(o)
for name,prefix in [('LOCATION | 05 Bank','Bank'),('LOCATION | 06 Train Heist','Train'),('VEHICLE | Heist sedan','Sedan'),('LOCATION | 03 Casino','Casino')]:
    objects={o for o in bpy.data.collections[name].all_objects if o};mapping={}
    for o in objects:
        if not hasattr(o.data,'materials'):continue
        if data_users.get(o.data,set())-objects:o.data=o.data.copy()
        for i,m in enumerate(list(o.data.materials)):
            if not m or not(mat_users.get(m,set())-objects):continue
            if m not in mapping:
                copy=m.copy();copy.name=prefix+' | '+m.name;mapping[m]=copy
            o.data.materials[i]=mapping[m]
SCENE['persona_overhaul013_sources']=True
SCENE.frame_set(frame)
for layer,exclude in reversed(layers):layer.exclude=exclude
organize_master()
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('OVERHAUL013_SOURCES_SAVED')
