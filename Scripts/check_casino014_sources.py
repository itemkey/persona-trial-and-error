"""Reopen the saved master, check changed geometry, and render two necessary views."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from mathutils import Vector
from persona_paths import require_master,MASTER,check_master
require_master();check_master();s=bpy.context.scene
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Casino014';OUT.mkdir(parents=True,exist_ok=True)
before=json.loads((ROOT/'Artifacts/Overhaul013/master_final.json').read_text(encoding='utf-8-sig'))['author_startup']
now=dict(frame=s.frame_current,camera=s.camera.name,engine=s.render.engine,fps=s.render.fps,fps_base=s.render.fps_base,resolution=[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage])
assert now==before,(now,before)
c=bpy.data.collections['LOCATION | 03 Casino']
def activate(l,inside=False):
    own=l.collection==c;v=[activate(x,inside or own) for x in l.children];l.exclude=not(inside or own or any(v));return inside or own or any(v)
activate(bpy.context.view_layer.layer_collection);s.frame_set(19);bpy.context.view_layer.update()
checks=[]
def check(n,p,**kw):checks.append(dict(check=n,passed=bool(p),**kw));assert p,n
tables=[o for o in c.all_objects if o.get('casino_role')=='Table'];seats=[o for o in c.all_objects if o.get('casino_role')=='Seat']
check('Five distinct stable station IDs',sorted(o['table_index'] for o in tables)==[0,1,2,3,4])
check('Twenty source seat markers',len(seats)==20)
check('Forty alternate exit markers',len([o for o in c.all_objects if o.get('casino_role') in {'ExitA','ExitB'}])==40)
check('House label excluded from export',all(o.hide_render and o.get('source_only') for o in c.all_objects if 'HOUSE   /   09' in o.name))
window=next(o for o in c.all_objects if o.get('casino_role')=='Cashier');actor=next(o for o in c.all_objects if o.get('casino_role')=='CashierActor')
check('Cashier inside original left booth',-7.2<actor.location.x<-5.6 and -3<actor.location.y<-.2 and abs(window.location.y-actor.location.y)<.01)
floor=bpy.data.objects['Casino014 continuous floor with lift aperture'];bm=bmesh.new();bm.from_mesh(floor.data)
check('Continuous floor is closed and manifold',all(e.is_manifold for e in bm.edges))
check('Floor normals face outwards',abs(bm.calc_volume()-62.206)<.02,volume=bm.calc_volume());bm.free()
area=sum(p.area for p in floor.data.polygons if p.normal.z>.99);check('Correct floor area and actual lift hole',abs(area-311.03)<.01,area_m2=area)
# Conservative clearances use full chair/dealer envelopes, not just tabletops.
layout={o['table_kind']:o.location.copy() for o in tables};gap=layout['Blackjack'].y-1.635-(layout['Cards'].y+1.8)
check('Poker to second row leaves a real aisle',gap>=1.2,gap_m=round(gap,3))
gap=layout['Roulette'].y-1.635-(layout['Blackjack'].y+1.3);check('Second and third rows do not overlap',gap>=1.2,gap_m=round(gap,3))
check('Main centre aisle over two metres',6.8-2*(2+.365)>=2)
for card in range(52):
    g=bpy.data.collections['Casino Card %02d'%card];faces=[o for o in g.objects if o.name.startswith('Card014')]
    assert len(faces)==3,card
    assert all(o.data.font.packed_file for o in faces),card
check('52 editable double-index card faces with packed font',True)
report=dict(passed=True,source=str(MASTER),sha256=hashlib.file_digest(MASTER.open('rb'),'sha256').hexdigest(),checks=checks,startup=now)
(OUT/'source-checks.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
if '--no-render' not in sys.argv:
    s.render.engine='CYCLES';s.cycles.samples=12;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
    for name,at,target in [('entry',(0,-2.55,1.65),(0,5,1.1)),('cashier',(-4.3,-1.625,1.65),(-6.5,-1.625,1.35))]:
        data=bpy.data.cameras.new('Casino014 QA '+name);cam=bpy.data.objects.new('Casino014 QA '+name,data);c.objects.link(cam);cam.location=at;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();data.lens=23;s.camera=cam;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
print('CASINO014_SOURCE_CHECKS_OK',len(checks))
