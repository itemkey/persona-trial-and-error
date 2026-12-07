"""Unprepared bank: ten-second call and ordinary employee's full pressure time."""
import math
from phase4_checks import *
checks=[];completed=False
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
 check('Solo diagnostic host ready',lambda:peers_ready(1),30)
 send(op='vitals',health=100);send(op='heist_fixture',recon=0);send(op='clear_inventory');time.sleep(.4)
 for i,v in enumerate(state()['vehicles']):send(op='vehicle',id=v['id'],action='place',x=-2500,y=i*650,z=50,yaw=0)
 approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId='Bank');check('Bank streams',lambda:state()['run']['loaded'],35)
 send(op='board');time.sleep(.4);send(op='lift');check('Unprepared bank arrival',lambda:state()['run']['lift']==2,25)
 for c in state()['characters']:
  if c['npc']:send(op='ai_pause',actor=c['actor'],paused=True)
 staff=next(c for c in state()['characters'] if c.get('persistentId','').endswith('_heist_Employee0'));p=vec(staff['position']);send(op='fixture',definition='DA_Shotgun.DA_Shotgun',quantity=1,store=True);time.sleep(.3);place(0,p[0]-220,p[1],-12505);time.sleep(.4)
 e=vec(me()['camera']);p[2]+=30;d=[p[i]-e[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.3);send(op='interact');time.sleep(.3)
 start=state()['heist']['elapsed'];check('Unprepared call starts at ten seconds',lambda:5<state()['heist']['callAt']-state()['heist']['elapsed']<=10)
 wait(lambda:state()['heist']['elapsed']>=start+32,36);check('Ordinary employee does not use the fifteen-second shortcut',lambda:not state()['heist']['vault'])
 check('Ordinary employee opens after full pressure',lambda:state()['heist']['vault'],14)
 check('Pressure lasted at least thirty-nine seconds',lambda:state()['heist']['elapsed']>=start+39)
 check('Vault creates exactly twenty cash stacks',lambda:len([p for p in state()['props'] if p['definition']=='DA_Banknote'])==20)
 send(op='clear_inventory');send(op='board');time.sleep(.4);send(op='lift');check('Group can retreat before cordon',lambda:state()['run']['phase']==0,25)
 check('Leaving the cash grants no money',lambda:not any(s['definition']=='DA_Banknote' for s in me()['slots']))
 completed=True
finally:report('heist-unprepared',checks,completed=completed,fixtures='Paused AI, travel positions and diagnostic firearm; real-time pressure, production interaction and rewards')
