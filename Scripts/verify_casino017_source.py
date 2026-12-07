"""Read-only reopen: preserve canonical hierarchy and verify eight source clips."""
import sys,json,hashlib
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import MASTER,require_master,check_master
require_master();h=check_master();checks=[]
def check(n,v):assert v,n;checks.append(dict(check=n,passed=True))
check('One canonical scene and project root',len(bpy.data.scenes)==1 and len(bpy.context.scene.collection.children)==1 and bpy.context.scene.collection.children[0].name=='PERSONA | PROJECT')
lib=bpy.data.collections['CASINO | Gameplay resources 013'];clips=json.loads(lib['casino017_duel_clips']);check('Eight independently editable duel animations',len(clips)==8)
for name,rig,action in clips:
    a=bpy.data.actions.get(action);check(name+' source retained',a is not None and a.use_fake_user and a.asset_data is not None)
check('Dice and duel timings authored in master',json.loads(lib['casino017_timings'])['dice_roll_seconds']==3 and json.loads(lib['casino017_timings'])['dice_dealer_roll_seconds']==4)
check('Original casino poses retained',all(n in bpy.data.actions for n in ['Casino016 TableIdle','Casino016 TablePeek','Casino016 TableLounge','Casino013 Idle']))
check('Original revolver source retained',any(c.get('casino_resource')=='DuelGun' for c in lib.children))
check('No repository master',not (Path(__file__).resolve().parents[1]/'blender/persona_01.blend').exists())
out=Path(__file__).resolve().parents[1]/'Artifacts/Casino017';out.mkdir(parents=True,exist_ok=True);(out/'source.json').write_text(json.dumps(dict(sha256=hashlib.sha256(MASTER.read_bytes()).hexdigest(),checks=checks,hierarchy=h),ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO017_SOURCE_VERIFIED',len(checks))
