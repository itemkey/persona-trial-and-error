"""Read-only validation of imported heist assets and their saved master."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import unreal as u,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];checks=[]
def check(name,condition):
 assert condition,name
 checks.append(dict(check=name,passed=True))
def load(path):
 value=u.load_asset('/Game/Persona/'+path);assert value,path
 return value
manifest=json.loads((ROOT/'SourceArt/Heists/manifest.json').read_text(encoding='utf8'));sha=hashlib.sha256((PERSONA_MASTER).read_bytes()).hexdigest()
check('Export identifies the current saved master',manifest['source_sha256']==sha)
item=load('Heists/DA_Dynamite');extent=item.get_editor_property('mesh').get_bounds().box_extent
check('Dynamite is 23 by 15 by 7 centimetres',all(abs(a-b)<.1 for a,b in zip(sorted([extent.x*2,extent.y*2,extent.z*2]),[7,15,23])))
check('Neutral ambient imports as a cubemap',isinstance(load('Heists/T_HeistAmbient'),u.TextureCube))
for path in ['Heists/DA_Dynamite','Progression/DA_Banknote','Progression/DA_WB_3']:
 check(path+' has no generic NPC drop',load(path).get_editor_property('npc_drop_chance')==0)
for key in ['Bank','TrainHeist']:
 trial=load('Trials/DA_'+key)
 check(key+' is an available scenario',trial.get_editor_property('available') and str(trial.get_editor_property('scenario'))==key)
 check(key+' map exists',bool(load('Maps/L_'+key)))
check('Third assembly trial stays unavailable',not load('Trials/DA_WorkbenchLater').get_editor_property('available'))
car=load('Heists/DA_HeistCar');names={str(p.get_editor_property('name')) for p in car.get_editor_property('parts')}
check('Car has movable cabin and wheel parts',{'Door_FL','Door_FR','Door_RL','Door_RR','Trunk','Wheel_FL','Wheel_FR','Wheel_RL','Wheel_RR','Steering','Clutch','Brake','Throttle','Gear','Handbrake','Ignition'}<=names)
markers={str(n) for n in car.get_editor_property('markers')};check('Car has four seats and exits',all('Seat'+str(i) in markers and 'Entry'+str(i) in markers for i in range(4)))
front=u.get_default_object(u.load_class(None,'/Script/PersonaTrial.PersonaFrontWheel'));rear=u.get_default_object(u.load_class(None,'/Script/PersonaTrial.PersonaRearWheel'))
check('Only the front axle steers',front.get_editor_property('affected_by_steering') and not rear.get_editor_property('affected_by_steering'))
check('Both axles use the tested suspension rate',front.get_editor_property('spring_rate')==300 and rear.get_editor_property('spring_rate')==300)
out=ROOT/'Artifacts/Validation/heist-assets.json';out.write_text(json.dumps(dict(completed=True,source_sha256=sha,checks=checks),ensure_ascii=False,indent=2),encoding='utf8')
print('PERSONA_HEIST_ASSETS_VERIFIED',len(checks))
