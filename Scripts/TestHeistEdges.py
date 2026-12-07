"""Bank breach, cordon, loss and repeat run; deterministic timing fixtures."""
import math
from phase4_checks import *
checks=[];completed=False
def check(name,pred,seconds=15):wait(pred,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def aim(point,role=0):
 e=vec(me(role)['camera']);d=[point[i]-e[i] for i in range(3)];send(role,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def reconnect():
 reconnect_peers(4)
 check('Four connected players',lambda:len([c for c in state()['characters'] if not c['npc'] and not c['offline']])==4,35)
def start():
 for i,v in enumerate(state()['vehicles']):
  if v['owned']:send(op='vehicle',id=v['id'],action='place',x=-2000,y=i*650,z=50,yaw=0)
 approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId='Bank');check('Bank repeats successfully',lambda:all(state(i)['run']['loaded'] for i in range(4)),30)
 send(op='board');time.sleep(.4);send(op='lift');check('Bank reached',lambda:state()['run']['lift']==2,25)
 for c in state()['characters']:
  if c['npc']:send(op='ai_pause',actor=c['actor'],paused=True)
def qty(n):return sum(i['quantity'] for i in me()['slots'] if i['definition']==n)
def point(n):return next(p for p in state()['heistPoints'] if p['role']==n)
try:
 reconnect();check('Delivered train explosive is available',lambda:qty('DA_Dynamite')==1)
 start();p=vec(point('VaultControl')['position']);place(0,p[0]-90,p[1],-12880);send(op='slot',value=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_Dynamite'));time.sleep(.5);aim(p);send(op='interact')
 check('Charge consumes exactly one explosive',lambda:qty('DA_Dynamite')==0)
 send(op='interact');time.sleep(.3);check('Repeated placement does not add a second charge',lambda:qty('DA_Dynamite')==0)
 check('Vault physically breaches',lambda:state()['heist']['breached'],12)
 check('Breach yields twenty stacks once',lambda:len([p for p in state()['props'] if p['definition']=='DA_Banknote' and p['holder']==-1])==20)
 send(op='clear_inventory');time.sleep(.3);cash=next(p for p in state()['props'] if p['definition']=='DA_Banknote');p=vec(cash['position']);place(0,p[0]-90,p[1],-12880);time.sleep(.3);aim(p);send(op='interact');check('Trial cash acquired',lambda:qty('DA_Banknote')==100)
 send(op='heist_fixture',elapsed=state()['heist']['policeAt']+1);check('Bank cordon engages',lambda:state()['heist']['cordon'])
 for c in state()['characters']:
  if c['npc'] and not c['dead']:send(op='ai_pause',actor=c['actor'],paused=True)
 send(op='board');time.sleep(.4);send(op='lift');time.sleep(.5);check('Cordon rejects extraction',lambda:state()['run']['lift']==2)
 send(op='abort_heist');time.sleep(.5);check('One player cannot abort the whole group',lambda:state()['run']['phase']==10)
 for i in range(1,4):send(i,op='abort_heist')
 check('All votes return the group without cash',lambda:state()['run']['phase']==0 and qty('DA_Banknote')==0,10)
 check('Spent explosive stays spent',lambda:qty('DA_Dynamite')==0)
 send(op='heist_fixture',recon=0);start();send(op='heist_fixture',alarm=True);check('Unprepared call delay is ten seconds',lambda:5<state()['heist']['callAt']-state()['heist']['elapsed']<=10)
 send(op='board');time.sleep(.4);send(op='lift');check('Early retreat stays available',lambda:state()['run']['phase']==0,25)
 check('No cash or explosive is granted on repeat entry',lambda:qty('DA_Banknote')==0 and qty('DA_Dynamite')==0)
 completed=True
finally:report('heist-edges',checks,completed=completed,fixtures='Paused AI, travel positions, scenario clock; dynamite from prior train run, production consumption/rewards/abort')
