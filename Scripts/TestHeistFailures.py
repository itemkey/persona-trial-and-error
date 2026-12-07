"""Train deadlines, active armed bank guards, group defeat and clean retry."""
from phase4_checks import *
from lock013_checks import play_lock
checks=[];completed=False
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def start(trial):
 for i,v in enumerate(state()['vehicles']):
  if v['owned']:send(op='vehicle',id=v['id'],action='place',x=-2500,y=700*i,z=50,yaw=0)
 approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId=trial);check(trial+' loads',lambda:state()['run']['loaded'],35)
 send(op='board');time.sleep(.4);send(op='lift');check(trial+' arrival',lambda:state()['run']['lift']==2,25)
def back():
 send(op='board');time.sleep(.4);send(op='lift');check('Retreat returns to hub',lambda:state()['run']['phase']==0,25)
def car():return next(v for v in state()['vehicles'] if not v['owned'])
try:
 check('Diagnostics ready',lambda:bool(me()),40)
 start('TrainHeist');identity=car()['id'];send(op='heist_fixture',elapsed=61)
 check('Expired lock deadline loses the train',lambda:state()['heist']['missed'] and car()['locked'])
 p=vec(car()['position']);place(0,p[0]+130,p[1],-12505);time.sleep(.4);send(op='vehicle',id=identity,action='panel');time.sleep(.4)
 v=car();send(op='progression',action='casino',round='vehicle:'+identity,step=0,move='hack',value=v['hackSequence'][0]);time.sleep(.4)
 check('Expired hack cannot advance',lambda:car()['hackStep']==0 and car()['locked'])
 back();check('Failed train grants no dynamite or car',lambda:not any(s['definition']=='DA_Dynamite' for s in me()['slots']) and not any(v['id']==identity for v in state()['vehicles']))
 start('TrainHeist');v=car();identity=v['id'];p=vec(v['position']);place(0,p[0]+130,p[1],-12505);time.sleep(.4);send(op='vehicle',id=identity,action='panel');time.sleep(.4)
 play_lock(identity)
 send(op='heist_fixture',elapsed=181);check('Unlocked car away from crossing misses the train',lambda:state()['heist']['missed'] and not state()['heist']['stopped'])
 back();send(op='clear_inventory');send(op='heist_fixture',recon=0);start('Bank')
 send(op='vitals',health=1000);send(op='fixture',definition='DA_Shotgun.DA_Shotgun',quantity=1,store=True);time.sleep(.4)
 guard=next(c for c in state()['characters'] if c['npc'] and c.get('persistentId','').endswith('_heist_Guard1'));p=vec(guard['position']);place(0,p[0]-300,p[1],p[2]);time.sleep(.4)
 check('Armed entry triggers the unprepared alarm',lambda:0<state()['heist']['callAt']-state()['heist']['elapsed']<=10)
 check('Unpaused guard fires and damages the player',lambda:me()['health']<1000,18)
 for c in state()['characters']:
  if not c['npc'] and not c['offline']:send(op='kill_player',player=c['id'])
 check('Group defeat returns living players without trial loot',lambda:state()['run']['phase']==0 and not me()['dead'],20)
 check('No reward appears after defeat',lambda:not any(s['definition'] in ['DA_Banknote','DA_Dynamite'] for s in me()['slots']))
 start('Bank');check('Repeat run starts with a closed vault',lambda:not state()['heist']['vault'] and not state()['heist']['cordon']);back()
 completed=True
finally:report('heist-failures',checks,completed=completed,fixtures='Participant/car positions and scenario clock; active guard AI and normal alarm/death paths')
