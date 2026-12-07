"""Master-only heist authoring. Run Blender background with --disable-autoexec."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,math,runpy,json
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];MASTER=PERSONA_MASTER
assert Path(bpy.data.filepath).resolve()==MASTER.resolve()
def coll(name,parent):
    c=bpy.data.collections.get(name)
    if c is None:c=bpy.data.collections.new(name);parent.children.link(c)
    return c
def scene(name,root):
    s=bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    if root.name not in s.collection.children:s.collection.children.link(root)
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;bpy.context.window.scene=s
    def en(l):
        l.exclude=False
        for c in l.children:en(c)
    en(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update();return s
def mat(name,v,emit=0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(v,v,v,1)
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=1;p.inputs['Emission Color'].default_value=m.diffuse_color;p.inputs['Emission Strength'].default_value=emit
    m['unreal_package']='/Game/Persona/Heists/Materials/'+name;return m
stone=mat('M_Heist_Stone',.26);dark=mat('M_Heist_Graphite',.035);white=mat('M_Heist_Chalk',.72);steel=mat('M_Heist_Steel',.12);rubber=mat('M_Heist_Rubber',.014);lamp=mat('M_Heist_Lamp',.8,2)
font=bpy.data.fonts.load('C:/Windows/Fonts/arial.ttf',check_existing=True);font.pack()
def box(name,at,size,c,material=stone,parent=None):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(material)
    o=bpy.data.objects.new(name,me);c.objects.link(o);o.location=at;o.scale=size
    if parent:o.parent=parent
    return o
def empty(name,at,c,role='',index=0):
    o=bpy.data.objects.new(name,None);c.objects.link(o);o.location=at;o.empty_display_size=.3
    if role:o['heist_role']=role;o['heist_index']=index
    return o
def text(name,body,at,size,c,rotation=(math.pi/2,0,0),parent=None):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.font=font;d.materials.append(white)
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at;o.rotation_euler=rotation
    if parent:o.parent=parent
    return o
def beam(name,a,b,width,c,material=steel):
    a,b=Vector(a),Vector(b);o=box(name,(a+b)/2,(width,width,(b-a).length),c,material);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def camera(s,c,at,target,name):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=22;d.clip_end=3000;s.camera=o
def light(name,at,c,energy=1000,size=8):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);c.objects.link(o);o.location=at
def floors(c,x0,x1,y0,y1):
    # A real open well, surrounded by continuous supported ground.
    for i,(a,b,d,e) in enumerate([(x0,-3.15,y0,y1),(3.15,x1,y0,y1),(-3.15,3.15,y0,-3.15),(-3.15,3.15,3.15,y1)]):box('Ground '+str(i),((a+b)/2,(d+e)/2,-.2),(b-a,e-d,.4),c)
    for x,y,sx,sy in [(-3.1,0,.1,6.2),(3.1,0,.1,6.2),(0,-3.1,6.2,.1),(0,3.1,6.2,.1)]:box('Lift well',(x,y,-4),(sx,sy,8),c,dark)
    for x,y,sx,sy in [(x0, (y0+y1)/2,.4,y1-y0),(x1,(y0+y1)/2,.4,y1-y0),((x0+x1)/2,y0,x1-x0,.4),((x0+x1)/2,y1,x1-x0,.4)]:box('Physical perimeter',(x,y,3),(sx,sy,6),c,dark)
def road(points,c):
    for i,(a,b) in enumerate(zip(points,points[1:])):
        a,b=Vector((*a,.02)),Vector((*b,.02));o=box('Road '+str(i),(a+b)/2,((b-a).length+6,6,.04),c,dark);o.rotation_euler.z=math.atan2((b-a).y,(b-a).x)
        # Raised verges define the route while allowing overtaking/steering room.
        for side in [-1,1]:
            sidev=Vector((-(b-a).y,(b-a).x,0)).normalized()*3.4*side
            o=box('Road verge '+str(i),(a+b)/2+sidev,((b-a).length-1,.22,.18),c,stone);o.rotation_euler.z=math.atan2((b-a).y,(b-a).x)
def station(name,at,c,role,index=0):
    e=empty(name,at,c,role,index);box(name+' face',(0,0,0),(.36,.12,.28),c,dark,e);return e

# Rotate only the central island; the square floor opening is unchanged at 90 degrees.
hub=bpy.data.collections['LOCATION | 01 HUB'];scene('01 | HUB',hub)
if not hub.get('heist_facing_tv'):
    rotate=Matrix.Rotation(math.pi/2,4,'Z')
    for o in list(bpy.data.collections['HUB.01 | Centre lift'].all_objects)+list(bpy.data.collections['HUB.04 | Trial terminal'].objects):
        if not o.parent:o.matrix_world=rotate@o.matrix_world
    for i,o in enumerate(sorted(bpy.data.collections['HUB.05 | Player arrival'].objects,key=lambda o:o.name)):
        o.location=(-12,-1.8+i*1.2,.95);o.rotation_euler.z=math.atan2(4-o.location.y,58.11-o.location.x);o['unreal_pitch']=8.
    hub['heist_facing_tv']=True

locations=bpy.data.collections['01 | Локации']
bank=coll('LOCATION | 05 Bank',locations);s=scene('05 | Bank',bank)
if not bank.get('heist_authored'):
    ground=coll('B05 | District and road',bank);floors(ground,-30,200,-30,185);road([(0,7),(0,60),(60,60),(60,130),(120,130)],ground)
    arch=coll('B05 | Bank architecture',bank)
    # Upper slab has a real stair aperture; basement has complete floor and walls.
    for a,b,d,e in [(128,138.8,118,142),(141.2,156,118,142),(138.8,141.2,129,142)]:box('Bank ground slab',((a+b)/2,(d+e)/2,-.18),(b-a,e-d,.36),arch)
    box('Basement slab',(142,130,-4.02),(28.4,24.4,.44),arch)
    for x in [127.8,156.2]:
        box('Basement wall',(x,130,-1.95),(.4,24.8,3.7),arch)
    for y in [117.8,142.2]:box('Bank long wall',(142,y,.15),(28.8,.4,8),arch)
    box('Bank east wall',(156.2,130,2.1),(.4,24,4.2),arch)
    for y,length in [(122.2,8.4),(137.8,8.4)]:box('Bank front wall',(127.8,y,2.1),(.4,length,4.2),arch)
    box('Bank entry lintel',(127.8,130,3.65),(.4,7.2,1.1),arch)
    box('Bank roof',(142,130,4.45),(29,25,.3),arch)
    for i in range(24):box('Basement stair '+str(i),(140,118.9+i*.4,-(i+1)*3.8/24-.1),(2.2,.4,.2),arch)
    for side in [-1,1]:beam('Stair rail',(140+side*1.12,118.9,1),(140+side*1.12,128.3,-2.8),.055,arch)
    # Service partition keeps an unobstructed staff passage at the stair entrance.
    for y,length in [(125,9),(139.5,5)]:box('Staff partition',(141,y,2),(.18,length,4),arch)
    for y in [132,136]:
        box('Cashier counter',(141.2,y,1),(.8,2.7,.12),arch,steel)
        for y2 in [y-1.45,y+1.45]:box('Cashier pier',(141.2,y2,1.8),(.3,.16,3.6),arch)
        box('Cashier upper frame',(141.2,y,2.65),(.28,2.8,.5),arch,dark)
        box('Cashier desk',(143,y,.76),(1.2,2.4,.12),arch)
        for x in [142.5,143.5]:box('Desk leg',(x,y,.36),(.08,2.2,.72),arch,steel)
    for y in [121.5,125]:box('Office wall',(149,y,2),(13,.16,4),arch)
    # Vault partition with a genuine 2 m doorway.
    for y,length in [(124.3,13),(138.3,7.8)]:box('Vault wall',(145,y,-2),(.35,length,3.6),arch)
    box('Vault lintel',(145,132,-.55),(.35,2.1,.7),arch)
    door=empty('Vault door',(145,131,-3.8),arch,'VaultDoor')
    box('Vault leaf',(0,1,1.4),(.28,2,2.8),arch,steel,door)
    for z in [.4,1.4,2.4]:box('Vault lock bolt',(-.18,1,z),(.12,.7,.08),arch,dark,door)
    door.rotation_euler.z=0;door.keyframe_insert(data_path='rotation_euler',frame=1);door.rotation_euler.z=math.pi*.52;door.keyframe_insert(data_path='rotation_euler',frame=31);door.rotation_euler.z=0
    for i in range(3):
        e=empty('Vault debris '+str(i),(148+i,125,-3.72),arch,'VaultDebris',i);box('Broken steel plate',(0,0,0),(.8,.6,.12),arch,steel,e)
    props=coll('B05 | Furniture and objectives',bank)
    for i in range(20):empty('Cash bundle '+str(i),(148+(i%5)*1.25,128+(i//5)*2.5,-2.9),props,'Cash',i)
    for y in [128,130.5,133,135.5]:box('Cash shelf',(150.5,y,-3.22),(6.6,.8,.2),props,steel)
    for i,p in enumerate([(129,119,3),(129,141,3),(139,130,3),(151,123,3),(140,127,-.6),(146,134,-1)]):station('Camera '+str(i),p,props,'ReconCamera',i)
    station('Alarm procedure',(133,141,1.4),props,'ReconAlarm');station('Cashier information',(138,136,1.3),props,'ReconCashier')
    station('Vault controls',(144.3,130,-2.4),props,'VaultControl')
    for i,p in enumerate([(143,132,.95),(143,136,.95)]):empty('Employee '+str(i),p,props,'Employee',i)
    for i,p in enumerate([(130,122,.95),(137,139,.95),(150,123,.95),(132,136,.95),(146,119,.95),(135,125,.95)]):empty('Bank guard '+str(i),p,props,'Guard',i)
    for i,p in enumerate([(123,130,1),(0,35,1)]):
        e=empty('Cordon barrier '+str(i),p,props,'Cordon',i);box('Cordon shutter',(0,0,1),(1,7,4),props,steel,e)
    empty('Bank car',(0,11,.6),props,'Car');empty('Bank arrival',(0,0,0),props,'Arrival')
    for i,p in enumerate([(120,145,.95),(120,116,.95),(145,113,.95)]):empty('Police entry '+str(i),p,props,'Police',i)
    text('Bank sign','БАНК',(127.55,130,3.55),.65,props,(math.pi/2,0,-math.pi/2))
    for at in [(135,130,3.8),(150,130,-.35),(140,120,3.7)]:light('Bank ceiling',at,props,1800,10)
    light('Bank daylight',(100,90,65),ground,200000,160);camera(s,props,(122,125,1.7),(142,132,1.2),'Bank overview')
    bank['heist_authored']=True

train=coll('LOCATION | 06 Train Heist',locations);s=scene('06 | Train Heist',train)
if not train.get('heist_authored'):
    env=coll('T06 | Railway district',train);floors(env,-850,950,-30,510);road([(0,7),(10,7),(10,180),(160,180),(160,380),(360,380),(360,475)],env)
    for y in [459.25,460.75]:box('Rail', (0,y,.12),(1800,.075,.14),env,steel)
    for i in range(600):box('Sleeper '+str(i),(-850+i*3,460,.025),(.22,2.5,.05),env,dark)
    props=coll('T06 | Scenario markers',train);empty('Train arrival',(0,0,0),props,'Arrival');empty('Locked car',(10,12,.6),props,'Car');empty('Crossing',(360,460,0),props,'Crossing')
    for i,p in enumerate([(370,480,.95),(300,485,.95),(400,440,.95)]):empty('Rail police '+str(i),p,props,'Police',i)
    rolling=coll('T06 | Locomotive and wagons',train);root=empty('Train moving root',(330,460,0),rolling,'TrainRoot')
    box('Locomotive chassis',(0,0,1),(14,2.8,.7),rolling,dark,root);box('Locomotive engine',(-1,0,2.25),(9,2.6,1.8),rolling,steel,root)
    # Cab has floor, roof and three framed walls; its side doorway remains open.
    box('Cab floor',(5,0,1.45),(3,2.8,.15),rolling,steel,root);box('Cab roof',(5,0,3.8),(3.2,3,.15),rolling,steel,root)
    for x in [3.6,6.4]:
        for y in [-1.3,1.3]:box('Cab post',(x,y,2.6),(.12,.12,2.4),rolling,white,root)
    box('Cab front low wall',(6.45,0,1.9),(.1,2.8,.8),rolling,dark,root)
    for i in range(7):box('Cab step',(5,-2.8+i*.2,(i+1)*.2),(1.2,.22,.2),rolling,steel,root)
    e=empty('Machinist',(5,0,2.35),rolling,'Machinist');e.parent=root
    for w in range(5):
        x=-14-w*13
        box('Wagon '+str(w)+' floor',(x,0,1.1),(12,2.9,.25),rolling,steel,root);box('Wagon '+str(w)+' roof',(x,0,3.75),(12,3,.12),rolling,dark,root)
        for dx in [-5.9,5.9]:box('Wagon end',(x+dx,0,2.45),(.12,2.9,2.6),rolling,stone,root)
        for side in [-1,1]:
            for dx in [-3.5,3.5]:box('Wagon side',(x+dx,side*1.45,2.45),(4.8,.12,2.6),rolling,stone,root)
            for i in range(6):box('Wagon access step',(x,side*(2.75-i*.22),(i+1)*.19),(1.8,.24,.19),rolling,steel,root)
        box('Wagon coupling',(x+6.5,0,.9),(1.1,.25,.18),rolling,dark,root)
        for dx in [-4.5,4.5]:
            box('Bogie',(x+dx,0,.5),(1.9,2.1,.55),rolling,dark,root)
        for j in range(10):
            n=w*10+j;e=empty('Cargo '+str(n+1).zfill(3),(x-4.4+(j%5)*2.2,-.95 if j<5 else .95,1.25),rolling,'TrainBox',n);e.parent=root
            box('Cargo body',(0,0,.35),(1.3,.72,.7),rolling,steel,e)
            lid=box('Cargo lid',(0,0,.74),(1.34,.76,.06),rolling,dark,e);lid['crate_lid']=True
            text('Cargo number',str(n+1).zfill(3),(0,-.367,.4),.16,rolling,parent=e)
    root.location=(-650,460,0);root.keyframe_insert(data_path='location',frame=1);root.location=(330,460,0);root.keyframe_insert(data_path='location',frame=5401)
    s.frame_end=5401;s.frame_set(5401)
    light('Rail daylight',(200,250,100),env,500000,1000);camera(s,props,(350,450,1.7),(320,460,2),'Rail overview')
    train['heist_authored']=True

# Editable vehicle kit: reuse original body surface and door meshes, in a clean metric frame.
cars=coll('VEHICLE | Heist sedan',bpy.data.collections['03 | Транспорт']);s=scene('Library | Heist sedan',cars)
if not cars.get('heist_authored'):
    parts=coll('CAR | Moving parts',cars)
    def convert(v):return Vector((-(v.y+.11572)*1.45,v.x*1.5,(v.z+.24217)*1.2+.22))
    def original(name,source,mirror=False):
        mesh=bpy.data.objects[source].data.copy()
        for v in mesh.vertices:
            p=v.co.copy()
            if mirror:p.x=-p.x
            v.co=convert(p)
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        obj=bpy.data.objects.new(name,mesh);cars.objects.link(obj);obj['source_object']=source;return obj
    body=original('HeistCar Body','car_body');body['vehicle_part']='Body'
    for name,src,mirror in [('Door_FR','car_door',False),('Door_FL','car_door.003',False),('Door_RR','car_door.001',False),('Door_RL','car_door.001',True)]:
        o=original('HeistCar '+name,src,mirror);o['vehicle_part']=name
        pivot=Vector((max(v.co.x for v in o.data.vertices),sum(v.co.y for v in o.data.vertices)/len(o.data.vertices),.45))
        o.data.transform(Matrix.Translation(-pivot));o.location=pivot
    for name,x,y in [('FL',1.38,.8),('FR',1.38,-.8),('RL',-1.38,.8),('RR',-1.38,-.8)]:
        bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=20,radius1=.31,radius2=.31,depth=.22)
        mesh=bpy.data.meshes.new('Wheel '+name);bm.to_mesh(mesh);bm.free();mesh.transform(Matrix.Rotation(math.pi/2,4,'X'));mesh.materials.append(rubber)
        o=bpy.data.objects.new('HeistCar Wheel_'+name,mesh);cars.objects.link(o);o.location=(x,y,.33);o['vehicle_part']='Wheel_'+name
    for seat,(x,y) in enumerate([(.4,.4),(.4,-.4),(-.65,.4),(-.65,-.4)]):
        for name,at,size in [('cushion',(x,y,.5),(.55,.56,.14)),('back',(x-.25,y,.83),(.12,.56,.65))]:box('Seat '+str(seat)+' '+name,at,size,cars,dark)['vehicle_part']='Body'
        e=empty('Seat '+str(seat),(x,y,.56),cars);e['vehicle_marker']='Seat'+str(seat)
        e=empty('Entry '+str(seat),(x,1.35 if y>0 else -1.35,.95),cars);e['vehicle_marker']='Entry'+str(seat)
    box('Dashboard',(1.05,0,.82),(.35,1.45,.22),cars,dark)['vehicle_part']='Body'
    for name,p,size in [('Steering',(1,.4,1.0),(.045,.36,.36)),('Clutch',(1.25,.6,.35),(.15,.08,.025)),('Brake',(1.25,.4,.35),(.15,.08,.025)),('Throttle',(1.25,.23,.35),(.18,.06,.025)),('Gear',(.35,0,.64),(.05,.05,.25)),('Handbrake',(.05,.08,.62),(.25,.035,.035)),('Ignition',(.95,.2,.92),(.04,.04,.04)),('Trunk',(-1.65,0,.85),(.9,1.4,.08))]:
        o=box('HeistCar '+name,p,size,parts,steel);o['vehicle_part']=name
        o.keyframe_insert(data_path='rotation_euler',frame=1);o.rotation_euler.y=.3;o.keyframe_insert(data_path='rotation_euler',frame=20);o.rotation_euler.y=0
    e=empty('Driver camera',(.05,.4,1.12),cars);e['vehicle_marker']='Camera';e=empty('Cargo anchor',(-1.6,0,.55),cars);e['vehicle_marker']='Cargo'
    # Five-bone chassis/wheel skeleton for Chaos wheel placement. Original car rig is preserved.
    arm=bpy.data.armatures.new('HeistCar Skeleton');rig=bpy.data.objects.new('HeistCar Rig',arm);cars.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
    root=arm.edit_bones.new('Root');root.head=(0,0,.35);root.tail=(0,0,.55)
    for name,x,y in [('FL',1.38,.8),('FR',1.38,-.8),('RL',-1.38,.8),('RR',-1.38,-.8)]:
        b=arm.edit_bones.new('Wheel_'+name);b.head=(x,y,.33);b.tail=(x,y,.53);b.parent=root
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in [body]+[o for o in cars.objects if o.type=='MESH' and o.get('vehicle_part')=='Body' and o!=body]:
        group=o.vertex_groups.new(name='Root');group.add(list(range(len(o.data.vertices))),1,'REPLACE');mod=o.modifiers.new('Vehicle skeleton','ARMATURE');mod.object=rig
    light('Car studio',(1,-2,6),cars,1500,6);camera(s,cars,(4,4,2.3),(0,0,.7),'Car overview');cars['heist_authored']=True

kit=coll('HEIST | Items',bpy.data.collections['04 | Предметы и оружие'])
if not kit.get('heist_authored'):
    for i in range(3):box('Dynamite stick '+str(i),(0,(i-1)*.045,.03),(.23,.04,.06),kit,dark)['heist_item']='Dynamite'
    box('Dynamite band',(0,0,.03),(.05,.15,.07),kit,steel)['heist_item']='Dynamite';kit['heist_authored']=True
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
print('PERSONA_HEIST_MASTER_AUTHORED')
