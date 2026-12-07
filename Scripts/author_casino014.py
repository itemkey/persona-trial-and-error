"""Author the five-station casino in the canonical master, preserving its startup."""
import sys,math,shutil,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import MASTER,BLENDER_PROJECT,require_master,organize_master
import bpy,bmesh
from mathutils import Vector,Matrix
require_master();s=bpy.context.scene
if s.get('casino014_sources'):raise SystemExit('CASINO014_ALREADY_SAVED')
backup=BLENDER_PROJECT/'Backups/persona_01.before_casino014.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
frame=s.frame_current;layers=[]
def activate(l,inside=False):
    layers.append((l,l.exclude));own=l.collection.name=='LOCATION | 03 Casino'
    children=[activate(x,inside or own) for x in l.children]
    l.exclude=not(inside or own or any(children));return inside or own or any(children)
activate(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | 03 Casino'];old=list(root.all_objects)
def coll(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def mat(name,color,rough=.8):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;return m
white=mat('Casino014 | Warm paper',(.82,.81,.76));black=mat('Casino014 | Print',(.009,.011,.012));red=mat('Casino014 | Red ink',(.30,.025,.025));felt=mat('Casino014 | Quiet felt',(.055,.067,.067));steel=mat('Casino014 | Steel',(.12,.13,.14));concrete=mat('Casino014 | Continuous concrete',(.23,.24,.25),.95)
font=bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf',check_existing=True);font.pack()
def mesh(name,verts,faces,c,m):
    d=bpy.data.meshes.new(name);d.from_pydata(verts,[],faces);d.materials.append(m);d.update();o=bpy.data.objects.new(name,d);c.objects.link(o);return o
def box(name,at,size,c,m):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);d=bpy.data.meshes.new(name);bm.to_mesh(d);bm.free()
    for v in d.vertices:v.co*=Vector(size)
    d.materials.append(m);o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at;return o
def text(name,body,at,size,c,m=white,rotation=(0,0,0)):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.font=font;d.size=size;d.align_x='CENTER';d.materials.append(m)
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at;o.rotation_euler=rotation;return o
def marker(name,at,c,role,**props):
    o=bpy.data.objects.new(name,None);c.objects.link(o);o.location=at;o.empty_display_type='ARROWS';o.empty_display_size=.1;o['casino_role']=role
    for k,v in props.items():o[k]=v
    return o
def supersede(o):o['source_only']=True;o.hide_render=True
# Superseded sources remain editable and reachable; they are never exported.
for o in old:
    if any(t in o.name for t in ['HOUSE   /   09','Casino013 floor ','Casino013 cash ','Casino013 cashier','Casino013 editable wheel','Roulette pocket']):supersede(o)
    if any(c.name in {'D09 | Physical gaming tables 013','D09 | Animated dealers 013','D09 | Solo card opponent 013'} for c in o.users_collection):supersede(o)
    if o.get('casino_role') in {'Table','Seat','Dealer','Deck','Board','Cashier'}:supersede(o);o['casino_role']='Legacy'+o['casino_role']
    if any(c.name.startswith('Casino013 | ') or c.name.startswith('Casino013 dealer ') for c in o.users_collection):supersede(o)
    if 'Waiting benches' in o.name:supersede(o)
# Extend only the casino's rear architecture, keeping glyphs and furniture rigid.
for o in old:
    if o.get('source_only') or o.get('casino_dynamic'):continue
    if o.type=='MESH' and any(t in o.name for t in ['Gaming hall / shell','Ceiling coffers','Back wall fluting','Rear wall /']):
        o.data=o.data.copy();T=o.matrix_world.copy();inv=T.inverted()
        for v in o.data.vertices:
            p=T@v.co;p.y+=3*max(0,min(1,(p.y-7.8)/2));v.co=inv@p
        o.data.update()
    elif o.matrix_world.translation.y>7.8:
        T=o.matrix_world.copy();T.translation.y+=3;o.matrix_world=T
# Remove the shell's overlapping upward floor faces; the new floor owns them.
shell=bpy.data.objects['D09 · Gaming hall / shell'];bm=bmesh.new();bm.from_mesh(shell.data);bm.normal_update();T=shell.matrix_world
remove=[f for f in bm.faces if (T.to_3x3().inverted().transposed()@f.normal).normalized().z>.95 and abs((T@f.calc_center_median()).z)<.04]
bmesh.ops.delete(bm,geom=remove,context='FACES');bm.to_mesh(shell.data);bm.free();shell.data.update()
# One welded mesh, with an actual lift aperture and no internal coincident walls.
structure=coll('D09 | Casino 014 floor and signs',root)
xs=[-7.6,-2.85,2.85,7.6];ys=[-9.8,-8.85,-3.15,12.8];verts=[(x,y,z) for z in [-.2,0] for y in ys for x in xs];faces=[]
def vi(x,y,z):return z*16+y*4+x
cells={(x,y) for y in range(3) for x in range(3)}-{(1,1)}
for x,y in cells:
    q=[vi(x,y,1),vi(x+1,y,1),vi(x+1,y+1,1),vi(x,y+1,1)];faces.append(q);faces.append([v-16 for v in reversed(q)])
    for dx,dy,a,b in [(0,-1,q[0],q[1]),(1,0,q[1],q[2]),(0,1,q[2],q[3]),(-1,0,q[3],q[0])]:
        if (x+dx,y+dy) not in cells:faces.append((a,b,b-16,a-16))
floor=mesh('Casino014 continuous floor with lift aperture',verts,faces,structure,concrete)
tables=bpy.data.collections['D09 | Physical gaming tables 013'];people=bpy.data.collections['D09 | Animated dealers 013'];template=bpy.data.objects['D09 · Player chair'];src=bpy.data.objects['Heist Occupant Rig']
definitions=[(0,'Cards','ПОКЕР',(0,.2,0)),(4,'Blackjack','БЛЭКДЖЕК',(-3.4,4.9,0)),(1,'Dice','КОСТИ',(3.4,4.9,0)),(2,'Roulette','РУЛЕТКА',(-3.4,9.3,0)),(3,'Russian','РУССКАЯ РУЛЕТКА',(3.4,9.3,0))]
def person(name,at,yaw,c,action):
    g=coll(name,c);rig=src.copy();rig.data=src.data.copy();g.objects.link(rig);rig.name=name+' Rig';rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions[action].copy();rig.animation_data.action.name=name+' '+action;rig.animation_data.action.use_fake_user=True
    rig.location=at;rig.rotation_euler=(0,0,yaw);rig['casino_dynamic']=True
    mats={}
    for child in src.children:
        o=child.copy();o.data=child.data.copy();g.objects.link(o);o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o['casino_dynamic']=True
        for i,m in enumerate(list(o.data.materials)):
            if m not in mats:mats[m]=m.copy()
            o.data.materials[i]=mats[m]
        for mod in o.modifiers:
            if mod.type=='ARMATURE':mod.object=rig
    return rig
for index,kind,title,at in definitions:
    x,y,z=at;g=coll('Casino014 | '+kind,tables)
    box(kind+'014 table support',(x,y,.37),(2.65,1.2,.7),g,black)
    if kind in {'Cards','Blackjack'}:
        n=48;v=[(x+1.75*math.cos(i*math.tau/n),y+.825*math.sin(i*math.tau/n),zz) for zz in [.70,.82] for i in range(n)]
        f=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)];mesh(kind+'014 oval table',v,f,g,felt)
    else:box(kind+'014 table surface',(x,y,.76),(3.5,1.65,.12),g,felt)
    marker('Casino014 '+kind,at,g,'Table',table_index=index,table_kind=kind)
    # Non-colliding engraved signage. The runtime control strip has dynamic text.
    name=text(kind+'014 name',title,(x,y-.1,.823),.12,g,white);name['unreal_no_collision']=True
    for seat,(dx,dy,yaw) in enumerate([(-1.1,-1.27,0),(1.1,-1.27,0),(-2,.2,-math.pi/2),(2,.2,math.pi/2)]):
        p=marker(kind+'014 seat '+str(seat),(x+dx,y+dy,.56),g,'Seat',table_index=index,seat=seat);p.rotation_euler.z=yaw
        chair=template.copy();chair.data=template.data.copy();g.objects.link(chair);chair.name=kind+'014 chair '+str(seat);chair.location=(x+dx,y+dy,.535);chair.rotation_euler=(0,0,yaw);chair.hide_render=False;chair['source_only']=False
        for label,ex,ey in [('A',dx*1.35,dy*1.65),('B',dx*1.55,dy*1.45)]:marker(kind+'014 exit '+str(seat)+label,(x+ex,y+ey,.94),g,'Exit'+label,table_index=index,seat=seat)
        marker(kind+'014 view '+str(seat),(x+dx,y+dy,1.4),g,'View',table_index=index,seat=seat)
    marker(kind+'014 dealer',(x,y+1,0),g,'Dealer',table_index=index)
    rig=person('Casino014 Dealer '+kind,(x,y+1,0),0,people,'Casino013 Idle');rig['casino_table']=index
    if kind=='Dice':
        for side in [-1,1]:box('Dice014 rail '+str(side),(x+side*1.72,y,.9),(.06,1.7,.18),g,steel)
    if kind=='Roulette':marker('Roulette014 dynamic wheel',(x-.7,y,.825),g,'Wheel',table_index=index)
person('Casino014 Solo opponent',(1.4,1.55,0),0,people,'Heist Seated')
# The real cashier window is on the left wall, not a second counter in the hall.
cash=bpy.data.collections['D09 | Cashier 013'];marker('Casino014 cashier window',(-5.58,-1.625,1.12),cash,'Cashier')
cashier=person('Casino014 Cashier',(-6.60,-1.625,0),math.pi/2,cash,'Casino013 Idle');cashier['casino_cashier']=True
marker('Casino014 cashier actor',(-6.60,-1.625,0),cash,'CashierActor',unreal_yaw=-90)
sign=bpy.data.objects['D09 · CASHIER'];sign.data=sign.data.copy();sign.data.body='КАССА / ФИШКИ';sign.data.font=font;sign.data.size=.11;sign['unreal_no_collision']=True
text('Casino014 entrance guide','ПОКЕР · БЛЭКДЖЕК · КОСТИ\nРУЛЕТКА · РУССКАЯ РУЛЕТКА\nФИШКИ — В КАССЕ СЛЕВА',(0,-2.815,2.42),.10,structure,white,(math.pi/2,0,0))['unreal_no_collision']=True
# Enlarge and re-layout all 52 editable faces. Pips are explicit glyph geometry.
for card in range(52):
    g=bpy.data.collections['Casino Card %02d'%card];origin=Vector(g['export_origin']);x,y,z=origin
    for o in list(g.objects):
        if o.name.startswith('Card %02d face'%card):supersede(o)
        if o.type=='MESH' and 'paper' in o.name:
            o.data=o.data.copy()
            for v in o.data.vertices:v.co.x*=1.22;v.co.y*=1.22
            o.data.materials[0]=white
    rank=card%13+2;word=str(rank) if rank<=10 else {11:'J',12:'Q',13:'K',14:'A'}[rank];suit=['♠','♥','♦','♣'][card//13];ink=red if card//13 in [1,2] else black
    for i,(dx,dy,rz) in enumerate([(-.025,.032,0),(.025,-.032,math.pi)]):
        text('Card014 %02d index %d'%(card,i),word+'\n'+suit,(x+dx,y+dy,.0018),.013,g,ink,(0,0,rz))
    text('Card014 %02d centre'%card,suit if rank<=10 else word+'\n'+suit,(x,y-.008,.0018),.033 if rank<=10 else .022,g,ink)
back=bpy.data.collections['Casino Card Back']
for o in back.objects:
    o.data=o.data.copy()
    for v in o.data.vertices:v.co.x*=1.22;v.co.y*=1.22
# Source poses for lifting/reading the player's cards are editable, independent Actions.
for action in ['InspectCards','SelectExchange']:
    a=bpy.data.actions['Casino013 Reveal' if action=='InspectCards' else 'Casino013 Deal'].copy();a.name='Casino014 '+action;a.use_fake_user=True
for l,excluded in reversed(layers):l.exclude=excluded
s.frame_set(frame);s['casino014_sources']=True;s['casino014_layout']=[dict(index=i,kind=k,position=at) for i,k,t,at in definitions]
organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASINO014_SOURCE_SAVED',len(remove),'overlapping shell floor faces removed')
