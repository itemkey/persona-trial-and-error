
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];car=bpy.data.collections['VEHICLE | Heist sedan']
if not car.get('driver_anchors_revision'):
 for obj in car.all_objects:
  if obj.get('vehicle_part') in ['Clutch','Brake','Throttle']:obj.location.x-=.15
 for name,point in {'HandL':(1,.56,1),'HandR':(1,.24,1),'FootClutch':(1.1,.6,.35),'FootBrake':(1.1,.4,.35),'FootThrottle':(1.1,.23,.35)}.items():
  obj=bpy.data.objects.new('Driver '+name,None);car.objects.link(obj);obj.location=point;obj['vehicle_marker']=name
 car['driver_anchors_revision']=1
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
