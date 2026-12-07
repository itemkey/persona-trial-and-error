"""Train state, secrecy, lock replay, physical dynamite and save round-trip."""
import math
from phase4_checks import *
from lock013_checks import play_lock
checks=[];completed=False;identity=None;baseline_ids=set()
def check(name,pred,seconds=15):wait(pred,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def aim(point,role=0):
 eye=vec(me(role)['camera']);d=[point[i]-eye[i] for i in range(3)];send(role,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def car():return next(v for v in state()['vehicles'] if v['id']==identity) if identity else next(v for v in state()['vehicles'] if not v['owned'])
def reconnect():
 reconnect_peers(4)
 check('Four network players present',lambda:len([c for c in state()['characters'] if not c['npc'] and not c['offline']])==4,35)
def panel_action(value,step=None):
 v=car();send(op='progression',action='casino',round='vehicle:'+v['id'],step=v['hackPhase']*16+v['hackStep'] if step is None else step,move='hack',value=value);time.sleep(.3)
def dynamite():return sum(s['quantity'] for s in me()['slots'] if s['definition']=='DA_Dynamite')
try:
 check('Host diagnostics are ready',lambda:bool(me()),60)
 reconnect();check('Local diagnostics are ready',lambda:all(bool(me(i)) for i in range(4)),35)
 baseline_ids={v['id'] for v in state()['vehicles']}
 for i,v in enumerate(state()['vehicles']):send(op='vehicle',id=v['id'],action='place',x=-2200,y=i*600,z=50,yaw=0)
 approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId='TrainHeist');check('Train map reaches all peers',lambda:all(state(i)['run']['loaded'] for i in range(4)),30)
 send(op='board');time.sleep(.5);send(op='lift');check('Train arrival with four players',lambda:state()['run']['lift']==2,25)
 check('Exactly fifty indexed boxes',lambda:len({p['index'] for p in state()['heistPoints'] if p['role']=='TrainBox'})==50)
 check('No hidden crate or lock sequence on another peer',lambda:'winningBox' not in state(1)['heist'] and all('hackSequence' not in v for v in state(1)['vehicles']))
 original=car();identity=original['id'];secret=state()['heist']['winningBox'];p=vec(original['position']);place(0,p[0]+170,p[1],-12505);time.sleep(.4);aim([p[0],p[1],p[2]+70]);send(op='interact');time.sleep(.5)
 probes=play_lock(identity,save_once=True)
 check('Visible lock feedback and saved ignition phase complete',lambda:len(probes)>0 and car()['hackPhase']==2)
 reconnect();check('Crate selection survives loading the lock phase',lambda:state()['heist']['winningBox']==secret and len(state()['vehicles'])==len(baseline_ids)+1)
 check('Both lock and ignition phases completed',lambda:not car()['locked'])
 panel_action(original['hackSequence'][0],step=0);check('Replayed old lock action cannot reroll',lambda:not car()['locked'] and car()['hackPhase']==2)
 # Travel fixture places the same stolen car at the crossing. The production
 # scenario decides whether the approaching driver brakes and stops.
 send(op='vehicle',id=identity,action='place',x=36000,y=-46000,z=-12540,yaw=-90);time.sleep(.6);send(op='heist_fixture',elapsed=173)
 check('Driver brakes before the blocked crossing',lambda:state()['heist']['stopped'],12)
 for npc in state()['characters']:
  if npc['npc']:send(op='ai_pause',actor=npc['actor'],paused=True)
 box=next(p for p in state()['heistPoints'] if p['role']=='TrainBox' and p['index']==secret);p=vec(box['position']);place(0,p[0],-46000+math.copysign(26,p[1]+46000),-12385);time.sleep(.4);aim([p[0],p[1],p[2]+40]);send(op='interact')
 check('Winning box opens through the normal interaction',lambda:any(p['role']=='TrainBox' and p['index']==secret and p['open'] for p in state()['heistPoints']))
 check('Living driver prevents taking the objective',lambda:not any(p['definition']=='DA_Dynamite' for p in state()['props']))
 driver=next(c for c in state()['characters'] if c.get('persistentId')==state()['heist']['driver']);send(op='hit',actor=driver['actor'],bone='head',damage=10000)
 check('Driver defeat reveals one physical dynamite bundle',lambda:len([p for p in state()['props'] if p['definition']=='DA_Dynamite'])==1)
 time.sleep(.7);loot=next(p for p in state()['props'] if p['definition']=='DA_Dynamite');p=vec(loot['position']);p[2]+=3;aim(p);send(op='interact');check('Dynamite enters inventory',lambda:dynamite()==1)
 send(op='heist_fixture',elapsed=state()['heist']['policeAt']+1);check('Police arrive without closing extraction',lambda:state()['heist']['police'] and not state()['heist']['cordon'])
 for npc in state()['characters']:
  if npc['npc'] and not npc['dead']:send(op='ai_pause',actor=npc['actor'],paused=True)
 for role in range(4):place(role,-220 if role<2 else 220,-220 if role%2==0 else 220,-12505)
 time.sleep(.4);send(op='vehicle',id=identity,action='place',x=0,y=0,z=-12550,yaw=0);time.sleep(.8)
 check('Car is stationary and fully aboard before extraction',lambda:math.hypot(*vec(car()['position'])[:2])<40 and sum(v*v for v in vec(car()['velocity']))<400)
 send(op='lift');check('Dynamite returns despite the police',lambda:state()['run']['phase']==0 and dynamite()==1,25)
 check('Stolen car becomes one owned car',lambda:len(state()['vehicles'])==len(baseline_ids)+1 and car()['owned'] and car()['id']==identity)
 slot=state()['sector'];old_player=state()['localPlayer'];send(op='save');time.sleep(.3);send(op='load_sector',slot=slot)
 check('Car and dynamite restore once',lambda:state()['localPlayer']!=old_player and bool(me()) and dynamite()==1 and len(state()['vehicles'])==len(baseline_ids)+1 and car()['id']==identity,30)
 completed=True
finally:report('heist-train',checks,completed=completed,fixtures='Travel positions, elapsed scenario time, paused AI and driver damage; lock/boxes/rewards/escape use production code')
