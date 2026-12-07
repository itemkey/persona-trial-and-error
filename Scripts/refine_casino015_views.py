"""Keep the dealer's head in the default view and hands at the seat's edges."""
import sys,math,hashlib,shutil,time,runpy
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
require_master();stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
backup=MASTER.parent/'Backups'/('persona_before_casino015_views_'+time.strftime('%Y%m%d_%H%M%S')+'.blend');shutil.copy2(MASTER,backup)
casino=bpy.data.collections['LOCATION | 03 Casino']
for eye in [o for o in casino.all_objects if o.get('casino_role')=='Camera']:
    table=next(o for o in casino.all_objects if o.get('casino_role')=='Table' and o['table_index']==eye['table_index']);p=(eye.location-table.location)*100;p.y=-p.y
    focus=Vector((p.x*.28,p.y*.1,103));d=focus-p;yaw=math.atan2(d.y,d.x);eye['unreal_rotation']=[math.degrees(math.atan2(d.z,math.hypot(d.x,d.y))),math.degrees(yaw),0]
    for side in range(2):
        hand=next(o for o in casino.all_objects if o.get('casino_role')=='RestHand' and o['table_index']==eye['table_index'] and o['seat']==eye['seat'] and o['side']==side)
        q=p+Vector((math.cos(yaw),math.sin(yaw),0))*68+Vector((-math.sin(yaw),math.cos(yaw),0))*(36 if side else -36);q.z=83.8;hand.location=table.location+Vector((q.x,-q.y,q.z))/100
organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed externally';bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)

# Export only anchors here; refinement does not rerun initial kit authoring.
import json
root=Path(__file__).resolve().parents[1];out=root/'SourceArt/Casino013/manifest.json';data=json.loads(out.read_text(encoding='utf-8'));data['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest()
for row in data['tables']:
    table=next(o for o in casino.all_objects if o.get('casino_role')=='Table' and o['table_index']==row['index']);row['views']=[];row['rest_hands']=[]
    for seat in range(4):
        eye=next(o for o in casino.all_objects if o.get('casino_role')=='Camera' and o['table_index']==row['index'] and o['seat']==seat);p=(eye.location-table.location)*100
        assert -18<eye['unreal_rotation'][0]<-15, list(eye['unreal_rotation'])
        row['views'].append({'position':[p.x,-p.y,p.z],'rotation':list(eye['unreal_rotation'])})
        for side in range(2):
            hand=next(o for o in casino.all_objects if o.get('casino_role')=='RestHand' and o['table_index']==row['index'] and o['seat']==seat and o['side']==side);q=(hand.location-table.location)*100;row['rest_hands'].append([q.x,-q.y,q.z])
out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO015_REFINED_ANCHORS_SAVED',data['tables'][0]['views'][0])
