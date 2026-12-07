"""Rebody the driveable four-seat car in the canonical master. Blender metres, nose +X."""
import math
import shutil
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from persona_paths import require_master

master = require_master()
opened = master.stat()
car = bpy.data.collections['VEHICLE | Heist sedan']
if car.get('reference_sedan') or car.children.get('Sedan | Coachwork and cabin'):
    raise SystemExit('Reference sedan already authored')
backup = master.parent / 'Backups' / ('persona_01.before_sedan_%d.blend' % opened.st_mtime_ns)
if not backup.exists():
    shutil.copy2(master, backup)

def collection(name, parent):
    child = bpy.data.collections.new(name)
    parent.children.link(child)
    return child

# Preserve the previous editable car, its actions and the stock vehicle library.
archive = collection('Sedan | Previous gameplay bodywork', bpy.data.collections['99 | Архив'])
for obj in list(car.all_objects):
    if obj.get('vehicle_part'):
        archive.objects.link(obj)
        for owner in list(obj.users_collection):
            if owner == car or owner in car.children_recursive:
                owner.objects.unlink(obj)
shell = collection('Sedan | Coachwork and cabin', car)
moving = car.children['CAR | Moving parts']
materials = {}

def finish(key, color, rough, metal=0, opacity=1, glow=0):
    m = bpy.data.materials.get('Sedan_' + key) or bpy.data.materials.new('Sedan_' + key)
    rgba = (*color, 1)
    m.diffuse_color = (*color, opacity)
    m.use_nodes = True
    shader = m.node_tree.nodes.get('Principled BSDF')
    for socket, value in [('Base Color', rgba), ('Roughness', rough), ('Metallic', metal),
                          ('Alpha', opacity), ('Emission Color', rgba), ('Emission Strength', glow)]:
        shader.inputs[socket].default_value = value
    if opacity < 1:
        m.surface_render_method = 'BLENDED'
    materials[key] = m

finish('Pewter', (.253,.275,.293), .35, .43)
finish('Rim', (.40,.425,.45), .32, .68)
finish('Steel', (.20,.217,.227), .36, .58)
finish('Rubber', (.021,.025,.03), .76)
finish('Shadow', (.009,.012,.015), .67)
finish('Charcoal', (.047,.055,.062), .60)
finish('Cloth', (.105,.118,.128), .91)
finish('Stitch', (.070,.081,.090), .91)
finish('Glass', (.25,.32,.36), .19, .12, .17)
finish('Headlamp', (.80,.84,.86), .24, .12, glow=.15)
finish('Lens', (.32,.35,.37), .31, .23)
finish('SmokedLens', (.105,.116,.13), .29, .33)

class Mesh:
    def __init__(self, name, part='Body', pivot=(0,0,0)):
        self.name, self.part, self.pivot = name, part, Vector(pivot)
        self.v, self.f, self.slots, self.palette = [], [], [], []

    def verts(self, points):
        i = len(self.v)
        self.v.extend(Vector(p) - self.pivot for p in points)
        return list(range(i, len(self.v)))

    def face(self, ids, mat):
        if mat not in self.palette:
            self.palette.append(mat)
        self.f.append(list(ids))
        self.slots.append(self.palette.index(mat))

    def loft(self, loops, mat, caps=True, close=False):
        rings = [self.verts(loop) for loop in loops]
        for a,b in zip(rings, rings[1:] + (rings[:1] if close else [])):
            for i in range(len(a)):
                j = (i+1) % len(a)
                self.face([a[i],a[j],b[j],b[i]], mat)
        if caps:
            self.face(reversed(rings[0]), mat)
            self.face(rings[-1], mat)

    def prism(self, outline, delta, mat):
        self.loft([outline, [Vector(p)+Vector(delta) for p in outline]], mat)

    def box(self, center, size, mat, cut=.006):
        x,y,z = center
        a,b,h = (v/2 for v in size)
        c = min(cut,a*.4,b*.4,h*.6)
        def ring(z0, inset):
            A,B = a-inset,b-inset
            return [(x+u,y+v,z0) for u,v in [(A,B-c),(A-c,B),(-A+c,B),(-A,B-c),
                                               (-A,-B+c),(-A+c,-B),(A-c,-B),(A,-B+c)]]
        self.loft([ring(z-h,c/2),ring(z-h+c,0),ring(z+h-c,0),ring(z+h,c/2)],mat)

    def rod(self, a, b, radius, mat, n=8, radius_end=None):
        A,B = Vector(a),Vector(b)
        axis = (B-A).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        self.loft([[p+r*(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n)) for i in range(n)]
                   for p,r in [(A,radius),(B,radius if radius_end is None else radius_end)]], mat)

    def save(self):
        data = bpy.data.meshes.new('Sedan | '+self.name)
        data.from_pydata(self.v, [], self.f)
        for mat in self.palette:
            data.materials.append(materials[mat])
        for face,slot in zip(data.polygons,self.slots):
            face.material_index = slot
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
        assert not data.validate(), self.name
        assert min(f.area for f in data.polygons) > 1e-10, self.name
        # Dominant-axis UVs keep vertical fascias and cabin trim editable too.
        uv = data.uv_layers.new(name='SurfaceUV')
        for f in data.polygons:
            axis = max(range(3),key=lambda j: abs(f.normal[j]))
            for i in f.loop_indices:
                co = data.vertices[data.loops[i].vertex_index].co
                uv.data[i].uv = (co[(axis+1)%3],co[(axis+2)%3])
        obj = bpy.data.objects.new('Sedan | '+self.name,data)
        (shell if self.part=='Body' else moving).objects.link(obj)
        obj.location = self.pivot
        obj['vehicle_part'] = self.part
        return obj

def interpolate(x, keys):
    if x <= keys[0][0]:
        return keys[0][1]
    for (a,lo),(b,hi) in zip(keys,keys[1:]):
        if x <= b:
            return lo+(hi-lo)*(x-a)/(b-a)
    return keys[-1][1]

def deck_z(x):
    return interpolate(x,[(-2.16,.889),(-1.43,.961),(1.05,.955),(2.17,.816)])

def flank(x,z):
    taper = interpolate(x,[(-2.16,.043),(-1.82,0),(1.84,0),(2.17,.04)])
    return interpolate(z,[(.22,.846),(.34,.889),(.67,.907),(.79,.907),(.95,.856)])-taper

axles = (-1.38,1.38)
radius = .406
# Vertical cut at each arch end keeps the hoop open down to the sill.
def arch_samples(a,b):
    points = [(a,.233),(b,.233)]
    for cx in axles:
        arc = [(cx+radius*math.cos(i*math.pi/10),.331+radius*math.sin(i*math.pi/10)) for i in range(11)]
        for x,z in arc:
            if a < x < b:
                points.append((x,z))
        for x in (a,b):
            if abs(x-cx)<radius:
                arc.sort()
                points = [(u,interpolate(x,arc) if u==x else v) for u,v in points]
        for end in (cx-radius-.004,cx+radius+.004):
            if a<end<b:
                points.append((end,.233))
    for x in [-1.82,1.05,1.84,-1.43]:
        if a<x<b and min(abs(x-c) for c in axles)>radius+.01:
            points.append((x,.233))
    return sorted(points)

def side_skin(mesh,a,b,s,door):
    rows = []
    for x,low in arch_samples(a,b):
        top = deck_z(x)
        levels = [low, max(.35,low+.02), max(.765,low+.04), top-.034,top]
        outer=[(x,s*flank(x,z),z) for z in levels]
        inside=[(x,y-s*(.050 if door else .044),z) for x,y,z in reversed(outer)]
        rows.append(outer+inside)
    mesh.loft(rows,'Pewter')
    if door:
        xc=(a+b)/2
        mesh.box((xc,s*.822,.662),((b-a)*.87,.056,.195),'Charcoal',.024)
        mesh.box((xc+.075,s*.777,.642),(.33,.075,.050),'Cloth',.017)
        mesh.box((a+.15,s*(flank(a+.15,.823)+.009),.823),(.141,.025,.033),'Rubber',.007)
        mesh.box((a+.15,s*(flank(a+.15,.83)+.025),.831),(.112,.014,.014),'Steel',.003)

def window(mesh,quad,inner,thick):
    outer,inner = [Vector(p) for p in quad],[Vector(p) for p in inner]
    d=Vector(thick)
    # One continuous sash, a recessed gasket and an actual see-through pane.
    mid=[p.lerp(q,.73) for p,q in zip(outer,inner)]
    for rim,opening,mat in [(outer,mid,'Pewter'),(mid,inner,'Rubber')]:
        rings=[mesh.verts(loop) for loop in [rim,opening,[p+d for p in opening],[p+d for p in rim]]]
        for a,b in zip(rings,rings[1:]+rings[:1]):
            for i in range(4):
                j=(i+1)%4
                mesh.face([a[i],a[j],b[j],b[i]],mat)
    mesh.face(mesh.verts([p+d*.53 for p in inner]),'Glass')

def side_window(s, xz):
    return [(x,s*(.855-(z-.95)*.242),z) for x,z in xz]

body=Mesh('Shell, fenders and roof')
body.box((0,0,.252),(3.90,1.15,.095),'Shadow',.03)
body.box((.092,0,.25),(2.43,1.49,.058),'Charcoal')
body.box((1.274,0,.589),(.061,1.51,.524),'Charcoal')
for s in [-1,1]:
    side_skin(body,-2.16,-1.046,s,False)
    side_skin(body,.976,2.17,s,False)
    body.box((-.031,s*.818,.251),(1.97,.115,.07),'Pewter')
    body.box((-.031,s*.865,.255),(1.96,.042,.034),'Rubber')
    for cx in axles:
        shape=[(cx+radius+.002,.233)]+[(cx+radius*math.cos(i*math.pi/10),.331+radius*math.sin(i*math.pi/10)) for i in range(11)]+[(cx-radius-.002,.233)]
        # Arches are open cavities. Their liners sit behind the sheet-metal edge.
        for (x,z),(u,h) in zip(shape,shape[1:]):
            p=[(x,s*.852,z-.003),(u,s*.852,h-.003),(u,s*.55,h-.003),(x,s*.55,z-.003)]
            body.face(body.verts(p if s>0 else p[::-1]),'Shadow')
    for front,ends,outer,inner in [
        (True,(-.103,.965),[(.965,.956),(.518,1.509),(-.103,1.526),(-.103,.957)],
          [(.899,.985),(.494,1.470),(-.060,1.480),(-.060,.985)]),
        (False,(-1.035,-.114),[(-.114,.957),(-.114,1.526),(-.822,1.511),(-1.035,.958)],
          [(-.156,.985),(-.156,1.480),(-.783,1.468),(-.978,.986)])]:
        tag=('F' if front else 'R')+('L' if s>0 else 'R')
        door=Mesh('Door '+tag,'Door_'+tag,(ends[1],s*.864,.65))
        side_skin(door,*ends,s,True)
        window(door,side_window(s,outer),side_window(s,inner),(0,-s*.026,0))
        if front:
            door.rod((.871,s*.85,1.003),(.863,s*.943,1.025),.025,'Rubber')
            door.box((.850,s*.966,1.042),(.135,.108,.083),'Rubber',.017)
            door.box((.781,s*.969,1.044),(.008,.083,.061),'Rim',.003)
        door.save()
    # Solid sail panel meets the rear screen; short A-pillar closes the screen-to-door gap.
    for outline in [[(-1.436,.956),(-.905,1.521),(-.830,1.511),(-1.044,.956)],
                    [(.974,.955),(.525,1.513),(.686,1.521),(1.254,.934)]]:
        body.prism(side_window(s,outline),(0,-s*.036,0),'Pewter')
    post=side_window(s,[(-.134,.947),(-.134,1.526),(-.086,1.526),(-.086,.947)])
    body.prism([(x,y-s*.039,z) for x,y,z in post],(0,-s*.031,0),'Rubber')
    body.box((-.109,s*.791,.610),(.057,.071,.686),'Charcoal')
    body.box((1.128,s*.759,.588),(.360,.056,.523),'Charcoal')

def transverse(x,half,z,crown,bottom):
    return [(x,-half,bottom),(x,half,bottom),(x,half,z-.009),(x,half*.89,z),
            (x,0,z+crown),(x,-half*.89,z),(x,-half,z-.009)]

body.loft([transverse(x,w,z,.015,z-.046) for x,w,z in
           [(-.915,.716,1.526),(-.805,.726,1.546),(.605,.727,1.548),(.689,.717,1.523)]],'Pewter')
for sign,base,peak in [(1,1.258,.687),(-1,-1.442,-.906)]:
    bottom=deck_z(base)-.002
    corners=[(base,-.854,bottom),(base,.854,bottom),(peak,.716,1.522),(peak,-.716,1.522)]
    inner=[(base-sign*.024,-.803,bottom+.024),(base-sign*.024,.803,bottom+.024),
           (peak+sign*.026,.678,1.491),(peak+sign*.026,-.678,1.491)]
    window(body,corners,inner,(-sign*.012,0,-.008))

# Hood and trunk have independent shut lines and a slight crown.
for x0,x1 in [(1.251,2.158),(-2.148,-1.446)]:
    is_hood=x0>0
    panel=body if is_hood else Mesh('Boot lid','Trunk',(x1,0,deck_z(x1)-.012))
    steps=[x0,(x0+x1)/2,x1]
    panel.loft([transverse(x,flank(x,deck_z(x))-.068,deck_z(x)-.006,.010,deck_z(x)-.036) for x in steps],'Pewter')
    for s in [-1,1]:
        body.loft([[(x,s*y,z) for y,z in [(flank(x,deck_z(x))-.060,deck_z(x)-.009),
                    (flank(x,deck_z(x))-.002,deck_z(x)),(flank(x,deck_z(x))-.002,deck_z(x)-.031),
                    (flank(x,deck_z(x))-.060,deck_z(x)-.033)]] for x in steps],'Pewter')
    if not is_hood:
        panel.save()
body.box((-1.783,0,.48),(.70,1.29,.061),'Charcoal')
for s in [-1,1]:
    body.box((-1.81,s*.67,.665),(.66,.043,.375),'Charcoal')
body.box((-1.435,0,.700),(.05,1.39,.428),'Charcoal')
body.box((-2.120,0,.844),(.070,1.624,.099),'Pewter')
body.loft([transverse(x,.85,deck_z(x)-.019,.008,deck_z(x)-.043) for x in (1.145,1.25)],'Charcoal')
body.box((-1.196,0,.894),(.46,1.63,.05),'Charcoal')
body.save()

fascia=Mesh('Fascias, lamps and grille')
for end in (-1,1):
    x=2.13*end
    fascia.box((x,0,.56),(.072,1.69,.465),'Pewter',.026)
    fascia.box((2.19*end,0,.384),(.155,1.80,.157),'Rubber',.035)
    fascia.box((2.262*end,0,.391),(.023,1.731,.035),'Charcoal',.009)
    for s in (-1,1):
        fascia.box((2.25*end,s*.61,.394),(.075,.103,.182),'Rubber',.014)
fascia.box((2.170,0,.685),(.035,.919,.234),'Steel')
fascia.box((2.191,0,.684),(.014,.892,.211),'Shadow')
for i in range(-10,11):
    fascia.box((2.201,i*.042,.684),(.010,.008,.201),'Charcoal',.002)
for i in range(-2,3):
    fascia.box((2.209,0,.684+i*.039),(.009,.883,.008),'Steel',.002)
for s in (-1,1):
    fascia.box((2.169,s*.658,.678),(.055,.399,.233),'Rubber')
    for j in (0,1):
        y=s*(.555+j*.180)
        fascia.box((2.204,y,.706),(.022,.168,.126),'Headlamp',.008)
        for k in (-2,-1,0,1,2):
            fascia.box((2.217,y+k*.028,.705),(.005,.004,.106),'Lens',.001)
    fascia.box((2.205,s*.647,.600),(.023,.349,.052),'Lens')
    fascia.box((2.204,s*.847,.676),(.022,.028,.193),'SmokedLens')
    fascia.box((-2.170,s*.595,.705),(.040,.452,.143),'Shadow')
    for j in range(4):
        fascia.box((-2.195,s*(.425+.108*j),.706),(.013,.099,.108),
                   'Lens' if j==0 else 'SmokedLens',.005)
    fascia.box((-2.096,s*.849,.712),(.063,.015,.101),'SmokedLens',.004)
fascia.box((-2.173,0,.62),(.013,.354,.096),'Charcoal')
fascia.save()

for x in axles:
    for s in (-1,1):
        tag=('F' if x>0 else 'R')+('L' if s>0 else 'R')
        wheel=Mesh('Road wheel '+tag,'Wheel_'+tag,(x,s*.80,.33))
        def lathe(profile,mat):
            rings=[[(x+r*math.cos(i*math.tau/32),s*(.80+d),.33+r*math.sin(i*math.tau/32))
                    for i in range(32)] for d,r in profile]
            wheel.loft(rings,mat,False,True)
        lathe([(-.100,.195),(-.103,.268),(-.084,.302),(-.062,.314),(.061,.314),
               (.085,.303),(.103,.273),(.105,.202),(.095,.191)],'Rubber')
        for d in (-.033,.032):
            lathe([(d-.003,.3142),(d+.003,.3142),(d+.003,.313),(d-.003,.313)],'Shadow')
        lathe([(.097,.205),(.109,.201),(.111,.186),(.101,.180),(.093,.183)],'Rim')
        wheel.rod((x,s*.884,.33),(x,s*.909,.33),.183,'Shadow',32)
        lathe([(.110,.178),(.117,.168),(.125,.124),(.127,.055),(.110,.052)],'Steel')
        wheel.rod((x,s*.921,.33),(x,s*.933,.33),.060,'Rim',24,.049)
        for i in range(10):
            a=i*math.tau/10
            px,pz=x+.155*math.cos(a),.33+.155*math.sin(a)
            wheel.rod((px,s*.918,pz),(px,s*.921,pz),.012,'Shadow',8)
        wheel.save()

cabin=Mesh('Seats and driver instruments')
# Cushions follow the original occupant pelvis and leg anchors. Shoulders and
# head restraints are tapered; the rear bench leaves the tunnel clear.
for x in (.40,-.65):
    for y in (.40,-.40):
        cabin.box((x,y,.353),(.54,.55,.114),'Charcoal',.033)
        cabin.box((x+.015,y,.418),(.508,.473,.101),'Cloth',.034)
        for side in (-1,1):
            cabin.box((x+.003,y+side*.248,.435),(.476,.074,.114),'Stitch',.026)
        def back(z,dx,w,th):
            return [(x+dx+th,y-w,z),(x+dx+th,y+w,z),(x+dx+.02,y+w+.018,z),
                    (x+dx-th,y+w-.004,z),(x+dx-th,y-w+.004,z),(x+dx+.02,y-w-.018,z)]
        cabin.loft([back(.442,-.202,.249,.068),back(.68,-.254,.258,.063),
                    back(.927,-.296,.217,.048),back(.974,-.307,.188,.043)],'Cloth')
        for dy in (-.078,.078):
            cabin.rod((x-.306,y+dy,.962),(x-.313,y+dy,1.046),.010,'Steel')
        cabin.box((x-.318,y,1.079),(.105,.297,.134),'Cloth',.028)
        for i in range(-2,3):
            cabin.box((x+.018,y+i*.072,.470),(.361,.006,.003),'Stitch',.001)
        for dy in (-.29,.29):
            cabin.rod((x-.08,y+dy,.34),(x-.061,y+dy,.468),.018,'Shadow')
cabin.loft([[(x,y,z) for x,z in [(1.10,.712),(1.27,.712),(1.27,.910),
               (1.152,.939),(1.062,.934),(1.050,.861)]] for y in [-.79,.79]],'Charcoal')
cabin.loft([[(x,y,z) for x,z in [(1.087,.899),(1.184,.899),(1.117,1.050),
               (1.085,1.050),(1.074,1.037),(1.087,1.029)]] for y in [.168,.633]],'Shadow')
for y,r in [(.488,.055),(.337,.055),(.221,.030)]:
    cabin.rod((1.088,y,.978),(1.081,y,.978),r,'Rim',24)
    cabin.rod((1.081,y,.978),(1.077,y,.978),r*.93,'Shadow',24)
    for i in range(9):
        ang=math.radians(-135+33.75*i)
        v,w=math.sin(ang),math.cos(ang)
        cabin.rod((1.075,y+r*.69*v,.978+r*.69*w),(1.075,y+r*.79*v,.978+r*.79*w),.0014,'Lens',4)
    cabin.rod((1.074,y,.978),(1.074,y-r*.40,.978+r*.42),.0025,'Headlamp',4)
for y in (-.56,-.11,.71):
    cabin.box((1.053,y,.86),(.032,.153,.063),'Shadow')
    for j in (-1,0,1):
        cabin.box((1.036,y,.858+j*.013),(.015,.13,.004),'Steel',.001)
cabin.box((.39,0,.393),(1.06,.212,.233),'Charcoal',.029)
cabin.box((.35,0,.515),(.160,.135,.021),'Rubber',.007)
cabin.rod((1.092,.4,.895),(1.007,.4,1),.035,'Charcoal')
cabin.rod((1.070,.20,.90),(.951,.20,.92),.020,'Rubber')
for y in (-.405,.405):
    cabin.rod((1.24,y-.28,.963),(1.202,y+.242,.990),.009,'Rubber')
cabin.rod((.568,0,1.489),(.554,0,1.405),.013,'Shadow')
cabin.box((.545,0,1.404),(.054,.223,.060),'Rubber',.009)
cabin.box((.515,0,1.404),(.010,.195,.041),'Rim',.003)
cabin.save()

steer=Mesh('Steering wheel','Steering',(1,.40,1))
loops=[]
for i in range(32):
    a=i*math.tau/32
    loop=[]
    for j in range(8):
        b=j*math.tau/8
        r=.169+.014*math.cos(b)
        loop.append((1+.014*math.sin(b),.40+r*math.cos(a),1+r*math.sin(a)))
    loops.append(loop)
steer.loft(loops,'Rubber',False,True)
for angle in (0,math.pi,math.pi*1.50):
    steer.rod((.987,.4,1),(1,.40+.163*math.cos(angle),1+.163*math.sin(angle)),.019,'Charcoal')
steer.box((.975,.40,1),(.046,.146,.069),'Rubber',.012)
steer.save()
for name,y,w in [('Clutch',.60,.073),('Brake',.40,.077),('Throttle',.23,.050)]:
    part=Mesh(name+' pedal',name,(1.175,y,.35))
    part.rod((1.175,y,.35),(1.12,y,.312),.012,'Steel')
    part.box((1.112,y,.306),(.066,w,.033),'Rubber')
    for j in (-1,0,1):
        part.box((1.108+j*.014,y,.324),(.004,w*.83,.004),'Charcoal',.001)
    part.save()
lever=Mesh('Manual shifter','Gear',(.35,0,.515))
lever.rod((.35,0,.518),(.335,0,.585),.049,'Rubber',12,.025)
lever.rod((.335,0,.581),(.30,0,.70),.011,'Steel')
lever.box((.30,0,.705),(.067,.058,.054),'Charcoal',.015)
lever.save()
lever=Mesh('Parking brake','Handbrake',(.05,.08,.56))
lever.rod((.05,.08,.56),(.22,.08,.574),.013,'Steel')
lever.rod((.165,.08,.574),(.283,.08,.584),.022,'Rubber')
lever.save()
key=Mesh('Ignition key','Ignition',(.95,.20,.92))
key.rod((.95,.20,.92),(.922,.20,.905),.010,'Steel')
key.box((.917,.20,.901),(.025,.038,.023),'Rubber')
key.save()

car['reference_sedan']=4
expected={'Trunk','Steering','Clutch','Brake','Throttle','Gear','Handbrake','Ignition'}
expected.update(prefix+tag for prefix in ('Door_','Wheel_') for tag in ('FL','FR','RL','RR'))
moving_parts=[o['vehicle_part'] for o in car.all_objects if o.get('vehicle_part') not in ('Body',None)]
assert set(moving_parts)==expected and len(moving_parts)==len(expected)
assert {o.get('vehicle_marker') for o in car.all_objects} >= {'Camera','Cargo',*['Seat'+str(i) for i in range(4)]}
assert bpy.context.scene.camera and len(bpy.data.scenes)==1
if master.stat().st_mtime_ns != opened.st_mtime_ns or master.stat().st_size != opened.st_size:
    raise RuntimeError('Master changed during authoring. Reopen the current master and reapply.')
bpy.ops.wm.save_as_mainfile(filepath=str(master))
print('SEDAN_MASTER_SAVED',len(moving_parts),'moving parts',len(shell.objects),'body groups')
