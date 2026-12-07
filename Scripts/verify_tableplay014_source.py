"""Read-only validation of the saved source kit and the actual serving ledge."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from persona_paths import require_master,MASTER,check_master
require_master();hierarchy=check_master();s=bpy.context.scene
startup=dict(scene=s.name,camera=s.camera.name,frame=s.frame_current,engine=s.render.engine,resolution=[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage])
def activate(l,inside=False):
    own=l.collection.name in {'LOCATION | 03 Casino','CASINO | Gameplay resources 013'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update();checks=[]
def check(n,p):checks.append(dict(check=n,passed=bool(p)));assert p,n
lib=bpy.data.collections['CASINO | Gameplay resources 013'];resources={c['casino_resource']:c for c in bpy.data.collections if c.get('casino_resource')}
check('Four authored chip denominations',all('Chip_'+str(n) in resources for n in [1,5,25,100]))
check('Table and cashier kit editable in source',all(n in resources for n in ['InventoryTray','PlayingRack','Muck','CashTray','CashBill','CashBundle','DuelGun','ModeHoldem','ModeDraw','RouletteLayout','DealerButton']))
check('Fifty-two actual card faces',all('Card_%02d'%i in resources for i in range(52)))
check('All source face fonts packed or built in',all(o.data.font.packed_file or o.data.font.name.startswith('Bfont') for c in resources.values() for o in c.objects if o.type=='FONT' and not o.hide_render and not o.get('source_only')))
check('Player and cashier Actions preserved',all(bpy.data.actions.get('Casino014 '+n) for n in ['PlayerReach','PlayerPeek','PlayerTap','PlayerStand','PlayerThrow','CashierIdle','CashierExchange']))
casino=bpy.data.collections['LOCATION | 03 Casino'];check('Five tables and forty alternate exits',len([o for o in casino.all_objects if o and o.get('casino_role')=='Table'])==5 and len([o for o in casino.all_objects if o and o.get('casino_role') in ['ExitA','ExitB']])==40)
check('Blocking house sign and audit booth excluded',all(o.hide_render and o.get('source_only') for o in casino.all_objects if o and ('HOUSE   /   09' in o.name or 'audit' in o.name.casefold())))
floor=bpy.data.objects['Casino014 continuous floor with lift aperture'];bm=bmesh.new();bm.from_mesh(floor.data);check('Floor manifold with outward normals',all(e.is_manifold for e in bm.edges) and bm.calc_volume()>0);bm.free()
o=bpy.data.objects['D09 · CASHIER / secure transaction window'];T=o.matrix_world;tops=[(T@p.center).z for p in o.data.polygons if (T.to_3x3()@p.normal).z>.9 and p.area>1 and 1.1<(T@p.center).z<1.3]
check('Counter tray supports on actual 1.16m ledge',any(abs(z-1.16)<.001 for z in tops))
check('No repository master recreated',not (Path(__file__).resolve().parents[1]/'blender/persona_01.blend').exists())
layout=resources['RouletteLayout']
for number in range(1,37):
    o=next(o for o in layout.objects if o.name=='Roulette number '+str(number));x,y=o.location.x*100,-o.location.y*100
    selected=round((x+40)/6.9)*3+round((10-y)/10)+1
    assert selected==number,(number,selected)
check('All 36 number labels match the server betting cells',True)
out=Path(__file__).resolve().parents[1]/'Artifacts/Casino014';out.mkdir(parents=True,exist_ok=True)
(out/'tableplay-source.json').write_text(json.dumps(dict(source=str(MASTER),sha256=hashlib.sha256(MASTER.read_bytes()).hexdigest(),startup=startup,hierarchy=hierarchy,checks=checks),ensure_ascii=False,indent=2),encoding='utf-8')
print('TABLEPLAY014_SOURCE_VERIFIED',len(checks))
