"""Read-only reopen audit: source geometry and chair poses, not runtime fixtures."""
import sys,hashlib,json
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,check_master
require_master();s=bpy.context.scene;hierarchy=check_master();checks=[]
def check(n,test):assert test,n;checks.append(dict(check=n,passed=True))
check('One canonical scene and project root',len(bpy.data.scenes)==1 and len(s.collection.children)==1 and s.collection.children[0].name=='PERSONA | PROJECT')
lib=bpy.data.collections['CASINO | Gameplay resources 013']
for key in ['CashTray','InventoryTray','PlayingRack','Muck']:
    c=next(c for c in lib.children if c.get('casino_resource')==key);active=[o for o in c.objects if not o.get('source_only')]
    check(key+' is one seamless editable source',len(active)==1 and bool(active[0].data.uv_layers))
    bm=bmesh.new();bm.from_mesh(active[0].data);check(key+' closed outward manifold',all(e.is_manifold for e in bm.edges) and bm.calc_volume()>0);bm.free()
    check(key+' historical sources retained',any(o.get('source_only') for o in c.objects))
check('European wheel has 37 editable numbers',len([o for o in bpy.data.objects if o.name.startswith('Casino016 pocket ') and o.type=='FONT'])==37)
check('Separate editable roulette ball',any(c.get('casino_resource')=='RouletteBall' for c in lib.children))
check('Dry click and table foley packed in source',all(any(x.get('casino_sound')==k and x.packed_file for x in bpy.data.sounds) for k in ['Dry','Card','Chips','Cloth']))
def activate(l,inside=False):
    own=l.collection.name in {'HEIST | Occupant poses','CASINO | Gameplay resources 013'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);rig=bpy.data.objects['Heist Occupant Rig'];poses={}
for kind in ['TableIdle','TablePeek','TableLounge','PlayerReach','PlayerTap','PlayerStand','PlayerThrow']:
    a=bpy.data.actions.get('Casino016 '+kind);check(kind+' independent chair action exists',bool(a));rig.animation_data.action=a;s.frame_set(19);bpy.context.view_layer.update();bones={n:list(rig.pose.bones[n].head) for n in ['pelvis','calf_l','calf_r','foot_l','foot_r']};poses[kind]=bones
    check(kind+' pelvis above cushion',abs(bones['pelvis'][2]-.65)<.005)
    check(kind+' feet grounded and knees bent',all(abs(bones['foot_'+side][2]-rig.data.bones['foot_'+side].head_local.z)<.01 and bones['calf_'+side][1]<-.1 for side in ['l','r']))
check('Twenty source camera views retained',len([o for o in bpy.data.objects if o.get('casino_role')=='Camera'])==20)
check('No repository master',not (Path(__file__).resolve().parents[1]/'blender/persona_01.blend').exists())
out=Path(__file__).resolve().parents[1]/'Artifacts/Casino016';out.mkdir(parents=True,exist_ok=True);(out/'source.json').write_text(json.dumps(dict(sha256=hashlib.sha256(MASTER.read_bytes()).hexdigest(),checks=checks,poses=poses,hierarchy=hierarchy),ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO016_SOURCE_VERIFIED',len(checks))
