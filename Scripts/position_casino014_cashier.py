import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if not s.get('tableplay014_cashier_reach'):
    stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
    for o in bpy.data.collections['D09 | Cashier 013'].all_objects:
        if o.get('casino_role')=='CashierActor' or (o.type=='ARMATURE' and o.name.startswith('Casino014 Cashier')):o.location.x=-6.05
    s['tableplay014_cashier_reach']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp;bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASINO014_CASHIER_REACH_SAVED')
