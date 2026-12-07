
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';MASTER=PERSONA_MASTER;stamp=MASTER.stat().st_mtime_ns
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import camera_snapshot
s=bpy.context.scene;b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'));cam=bpy.data.objects['CITY3 | Main camera — HUB Room view']
assert camera_snapshot(cam)==b['camera'],'The agreed camera itself was modified'
shutil.copy2(MASTER,OUT/'persona_01_with_latest_city_edits.blend')
s.camera=cam;s.frame_set(1);bpy.context.view_layer.update()
assert MASTER.stat().st_mtime_ns==stamp,'Master changed during the operation; reload before saving'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('AGREED_CAMERA_ACTIVE',flush=True)
