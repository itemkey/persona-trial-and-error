"""Authored chair-edge contacts, independent of the camera's diagonal gaze."""
import sys,math,json,hashlib,shutil,time
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
require_master();stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();shutil.copy2(MASTER,MASTER.parent/'Backups'/('persona_before_casino016_contacts_'+time.strftime('%Y%m%d_%H%M%S')+'.blend'));casino=bpy.data.collections['LOCATION | 03 Casino']
for hand in [o for o in casino.all_objects if o.get('casino_role')=='RestHand']:
    table=next(o for o in casino.all_objects if o.get('casino_role')=='Table' and o['table_index']==hand['table_index']);seat=int(hand['seat']);side=int(hand['side']);x,y=[(-110,127),(110,127),(-200,-20),(200,-20)][seat];angle=[-90,-90,0,-180][seat]*math.pi/180
    p=Vector((x,y,83.8))+Vector((math.cos(angle),math.sin(angle),0))*40+Vector((-math.sin(angle),math.cos(angle),0))*(32 if side else -32);hand.location=table.location+Vector((p.x,-p.y,p.z))/100
organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed: reload and merge contacts';bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
out=Path(__file__).resolve().parents[1]/'SourceArt/Casino013/manifest.json';data=json.loads(out.read_bytes());data['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest()
for row in data['tables']:
    table=next(o for o in casino.all_objects if o.get('casino_role')=='Table' and o['table_index']==row['index']);row['rest_hands']=[]
    for seat in range(4):
        for side in range(2):
            h=next(o for o in casino.all_objects if o.get('casino_role')=='RestHand' and o['table_index']==row['index'] and o['seat']==seat and o['side']==side);q=(h.location-table.location)*100;row['rest_hands'].append([q.x,-q.y,q.z])
out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO016_CONTACTS_SAVED_EXPORTED')
