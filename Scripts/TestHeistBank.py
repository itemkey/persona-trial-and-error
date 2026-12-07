"""Production interactions with opt-in travel/AI fixtures; four connected peers."""
import math
from phase4_checks import *
checks=[];completed=False
def check(name,pred,seconds=15):wait(pred,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def aim(point,role=0):
 eye=vec(me(role)['camera']);d=[point[i]-eye[i] for i in range(3)];send(role,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def point(role):return next(p for p in state()['heistPoints'] if p['role']==role)
def money():return sum(s['quantity'] for s in me()['slots'] if s['definition']=='DA_Banknote')
def choose_bank():
 if state()['run']['phase']==0:
  car=next(iter(state()['vehicles']),None)
  if car and me()['actor'] in car['seats']:send(op='vehicle',id=car['id'],action='control',move='exit',value=0);time.sleep(.3)
  approach_hub_terminal();time.sleep(.3);send(op='decision',accept=True,trialId='Bank');check('Bank streamed',lambda:all(state(i)['run']['loaded'] for i in range(4)),30)
  if car:send(op='vehicle',id=car['id'],action='place',x=0,y=0,z=50,yaw=-90);time.sleep(.5)
  send(op='board');time.sleep(.4);place(0,220,0,95);time.sleep(.4);send(op='lift');check('Four-player bank arrival',lambda:state()['run']['lift']==2,25)
try:
 check('Four peers connected',lambda:all(bool(me(i)) for i in range(4)),60)
 choose_bank();check('Bank has one car',lambda:len(state()['vehicles'])==1)
 # Deterministic safety fixture isolates interaction and economy checks from combat.
 for npc in state()['characters']:
  if npc['npc']:send(op='ai_pause',actor=npc['actor'],paused=True)
 for role in ['ReconCamera','ReconAlarm','ReconCashier']:
  p=vec(point(role)['position']);place(0,p[0]+100,p[1],-12505);time.sleep(.3);aim(p);send(op='interact');time.sleep(.3)
 check('Recon is shared with all four peers',lambda:all(state(i)['heist']['recon']==7 for i in range(4)))
 staff=next(c for c in state()['characters'] if c.get('persistentId','').endswith('_heist_Employee1'));p=vec(staff['position'])
 send(op='fixture',definition='DA_Shotgun.DA_Shotgun',quantity=1,store=True);time.sleep(.4);place(0,p[0]-220,p[1],-12505);time.sleep(.4);aim([p[0],p[1],p[2]+30]);send(op='interact')
 check('Recon delays the police call by 60 seconds',lambda:state()['heist']['callAt']-state()['heist']['elapsed']>55)
 check('Aimed employee interaction opens the vault',lambda:state()['heist']['vault'],20)
 check('Exactly twenty real cash bundles',lambda:len([p for p in state()['props'] if p['definition']=='DA_Banknote'])==20)
 send(op='clear_inventory');time.sleep(.3)
 cash=next(p for p in state()['props'] if p['definition']=='DA_Banknote');p=vec(cash['position']);place(0,p[0]-90,p[1],-12880);time.sleep(.4);aim(p);send(op='interact')
 check('Cash is picked up through the normal interaction',lambda:money()==100)
 # Carry it back on the platform. This test deliberately leaves the car outside.
 car=state()['vehicles'][0];send(op='vehicle',id=car['id'],action='place',x=0,y=-1000,z=-12550,yaw=-90);time.sleep(.5)
 for role in range(1,4):
  send(role,op='vehicle',id=car['id'],action='control',move='exit',value=0)
 time.sleep(.5);send(op='board');time.sleep(.4);send(op='lift');check('Cash physically arrives in the hub',lambda:state()['run']['phase']==0 and money()==100,25)
 check('Delivered money loses the run marker',lambda:not next(p for p in state()['props'] if p['actor']==me()['held']).get('trialRun',''))
 slot=state()['sector'];old=state()['localPlayer'];send(op='save');time.sleep(.3);send(op='load_sector',slot=slot)
 check('Saved cash restores without duplication',lambda:state()['localPlayer']!=old and bool(me()) and money()==100,30)
 check('Recon survives the visit and save',lambda:state()['heist']['recon']==7)
 completed=True
finally:report('heist-bank',checks,completed=completed,fixtures='AI paused; travel positions only; reward uses production employee/cash interactions')
