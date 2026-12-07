"""Reopen the saved master before running this read-only audit."""
import sys,hashlib,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from persona_paths import require_master,MASTER,check_master
require_master();hierarchy=check_master();s=bpy.context.scene;checks=[]
def check(n,test):assert test,n;checks.append(dict(check=n,passed=True))
check('One canonical scene and one root',len(bpy.data.scenes)==1 and list(s.collection.children)[0].name=='PERSONA | PROJECT')
check('Twenty source-authored camera anchors',len([o for o in bpy.data.objects if o.get('casino_role')=='Camera'])==20)
check('Default cameras preserve the refined dealer view',all(-18<o['unreal_rotation'][0]<-15 for o in bpy.data.objects if o.get('casino_role')=='Camera'))
check('Forty independent rest-hand contacts',len([o for o in bpy.data.objects if o.get('casino_role')=='RestHand'])==40)
check('Independent table-specific poses preserved',all(bpy.data.actions.get('Casino015 '+n) for n in ['TableIdle','TablePeek']))
check('Three packed table foley sources',len([a for a in bpy.data.sounds if a.get('casino_sound') and a.packed_file])==3)
g=next(c for c in bpy.data.collections if c.get('casino_resource')=='CashTray');active=[o for o in g.objects if not o.get('source_only')]
check('Tray has an actual base and four separate rims',len(active)==5)
for o in active:
    bm=bmesh.new();bm.from_mesh(o.data);check('Manifold outward tray part '+o.name,all(e.is_manifold for e in bm.edges) and bm.calc_volume()>0);bm.free()
check('Original tray source retained',any(o.get('source_only') for o in g.objects))
check('All 52 faces have large central ranks and suits',all(bpy.data.objects['Card014 %02d centre'%i].data.size>=.028 and len(bpy.data.objects['Card014 %02d centre'%i].data.body.splitlines())==2 for i in range(52)))
check('Felt words retained as hidden editable sources',all(bpy.data.objects[k+'014 name'].get('source_only') and bpy.data.objects[k+'014 name'].hide_render for k in ['Cards','Blackjack','Dice','Roulette','Russian']))
check('No repository Blender master',not (Path(__file__).resolve().parents[1]/'blender/persona_01.blend').exists())
out=Path(__file__).resolve().parents[1]/'Artifacts/Casino015';out.mkdir(exist_ok=True,parents=True)
(out/'source.json').write_text(json.dumps(dict(sha256=hashlib.sha256(MASTER.read_bytes()).hexdigest(),checks=checks,hierarchy=hierarchy),ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO015_SOURCE_VERIFIED',len(checks))
