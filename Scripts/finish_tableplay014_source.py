"""Place editable examples of the runtime table kit; add the roulette revolver."""
import sys,math,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from mathutils import Vector
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if s.get('tableplay014_scene'):raise SystemExit('TABLEPLAY_SCENE_ALREADY_SAVED')
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
dark=bpy.data.materials['Tableplay | Charcoal'];steel=bpy.data.materials['Tableplay | Metal'];paper=bpy.data.materials['Tableplay | Off white']
lib=bpy.data.collections['CASINO | Gameplay resources 013'];g=bpy.data.collections.new('Casino tableplay DuelGun');lib.children.link(g);g['casino_resource']='DuelGun';g['export_origin']=[0,0,0]
def box(name,at,size,m):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);d=bpy.data.meshes.new(name);bm.to_mesh(d);bm.free()
    for v in d.vertices:
        for i in range(3):v.co[i]*=size[i]
    d.materials.append(m);o=bpy.data.objects.new(name,d);g.objects.link(o);o.location=at;return o
def cylinder(name,at,r,h,rotation=(0,0,0)):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=r,radius2=r,depth=h);d=bpy.data.meshes.new(name);bm.to_mesh(d);bm.free();d.materials.append(steel);o=bpy.data.objects.new(name,d);g.objects.link(o);o.location=at;o.rotation_euler=rotation
box('Revolver | grip',(0,-.045,.025),(.032,.045,.080),dark).rotation_euler.x=-.25
box('Revolver | receiver',(0,0,.063),(.032,.10,.032),steel)
cylinder('Revolver | barrel',(0,.095,.073),.008,.12,(math.pi/2,0,0))
cylinder('Revolver | six chamber drum',(0,.015,.067),.022,.043,(math.pi/2,0,0))
for i in range(6):
    a=i*math.tau/6;box('Revolver | chamber notch '+str(i),(math.cos(a)*.021,.015,.067+math.sin(a)*.021),(.003,.035,.003),dark)
for at,size in [((0,-.006,.018),(.006,.045,.006)),((0,.016,.034),(.006,.006,.035))]:box('Revolver | trigger guard',at,size,steel)
box('Revolver | trigger',(0,-.004,.032),(.006,.007,.022),dark);box('Revolver | hammer',(0,-.057,.083),(.012,.012,.02),dark)
root=bpy.data.collections.new('D09 | Physical table play 014');bpy.data.collections['LOCATION | 03 Casino'].children.link(root)
resources={c['casino_resource']:c for c in lib.children if c.get('casino_resource')}
def instance(key,name,at,yaw=0):
    c=bpy.data.collections.new(name);root.children.link(c)
    for src in resources[key].objects:
        o=src.copy();o.data=src.data.copy();c.objects.link(o);o.name=name+' '+src.name;o['casino_dynamic']=True
        v=src.location.copy();v.rotate(__import__('mathutils').Euler((0,0,yaw)));o.location=Vector(at)+v;o.rotation_euler.z+=yaw
        for i,m in enumerate(list(o.data.materials)):o.data.materials[i]=m.copy()
racks=[(-1.20,-.45),(1.20,-.45),(-1.35,.38),(1.35,.38)];pockets=[(-1.38,-.33),(1.38,-.33),(-1.47,.20),(1.47,.20)];wagers=[(-.70,-.06),(.70,-.06),(-.95,.24),(.95,.24)];angles=[0,0,-math.pi/2,math.pi/2]
for spec in s['casino014_layout']:
    index=spec['index'];x,y,z=spec['position']
    for seat in range(4):
        yaw=angles[seat];rx,ry=racks[seat];px,py=pockets[seat];wx,wy=wagers[seat]
        instance('PlayingRack',f'Table {index} seat {seat} playing rack',(x+rx,y+ry,.84),yaw)
        instance('InventoryTray',f'Table {index} seat {seat} pocket tray',(x+px,y+py,.84),yaw)
        v=Vector((0,-.15,0));v.rotate(__import__('mathutils').Euler((0,0,yaw)));instance('BetLine',f'Table {index} seat {seat} betting line',(x+wx+v.x,y+wy+v.y,.825),yaw)
    instance('Muck',f'Table {index} discard',(x,y+.62,.84))
    if spec['kind']=='Cards':
        instance('ModeHoldem','Poker mode holdem',(x-.24,y+.42,.84));instance('ModeDraw','Poker mode draw',(x-.09,y+.42,.84))
    if spec['kind']=='Roulette':instance('RouletteLayout','Roulette physical betting layout',(x+.3,y,.84))
    if spec['kind']=='Russian':instance('DuelGun','Russian roulette source revolver',(x-.85,y-.35,.85))
instance('CashTray','Cashier exchange tray',(-5.65,-1.625,1.10),math.pi/2)
s['tableplay014_scene']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed externally';bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('TABLEPLAY014_SCENE_SAVED')
