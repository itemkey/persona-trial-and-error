"""One-player physical route with validated controls; no vehicle travel teleport."""
import math,shutil
from phase4_checks import *
from lock013_checks import play_lock
checks=[];completed=False;keys={};samples=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def car():return next(v for v in state()['vehicles'] if v['id']==identity)
def speed():return math.sqrt(sum(x*x for x in vec(car()['velocity'])))
def key(k,v):
 if keys.get(k,False)!=v:send(op='key',key=k,held=v);keys[k]=v
def tap(k):key(k,True);time.sleep(.15);key(k,False);time.sleep(.15)
def gear(n):
 key('LeftShift',True);time.sleep(.15);tap('One' if n==1 else 'Two')
def aim(p):
 e=vec(me()['camera']);d=[p[i]-e[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def pedal(throttle=0,brake=0,clutch=0,steer=0):
 send(op='drive',throttle=throttle,brake=brake,clutch=clutch,steer=steer)
def shift(n):
 pedal(.5,0,1);time.sleep(.12);send(op='vehicle',id=identity,action='control',move='gear',value=n);wait(lambda:car()['gear']==n,3)
def drive(points,label):
 end=time.monotonic()+175
 pedal(.6,0,1);time.sleep(.15)
 if car()['handbrake']:send(op='vehicle',id=identity,action='control',move='handbrake',value=0)
 if not car()['engine']:send(op='vehicle',id=identity,action='control',move='starter',value=0)
 shift(1)
 for index,target in enumerate(points):
  progress_at=time.monotonic();progress_position=vec(car()['position'])
  while True:
   vcar=car();p=vec(vcar['position']);distance=math.hypot(target[0]-p[0],target[1]-p[1]);v=speed();final=index==len(points)-1
   if distance<(70 if final else 600):break
   assert time.monotonic()<end,(label,index,p,v)
   if math.dist(p,progress_position)>100:progress_at=time.monotonic();progress_position=p
   assert time.monotonic()-progress_at<12,('No route progress',label,index,p)
   assert abs(float(vcar['rotation'].split('R=')[1].split()[0]))<60,('Vehicle rolled',label,index,p)
   if not vcar['engine']:
    pedal(.6,0,1);time.sleep(.15);send(op='vehicle',id=identity,action='control',move='starter',value=0)
   yaw=float(vcar['rotation'].split('Y=')[1].split()[0]);desired=math.degrees(math.atan2(target[1]-p[1],target[0]-p[0]));error=(desired-yaw+180)%360-180
   goal=240 if final and distance<1200 else 380 if distance<2400 or abs(error)>20 else 1200
   if v>1050 and goal>600 and vcar['gear']==1:shift(2)
   if v<650 and vcar['gear']==2:shift(1)
   effort=max(-1,min(1,(goal-v)/450));throttle=max(0,effort);brake=max(0,-effort)
   clutch=(.55 if throttle>.1 else 1) if v<200 else 0
   pedal(throttle,brake,clutch,max(-1,min(1,error/28)))
   samples.append([label,index,p[0],p[1],v,vcar['gear']]);time.sleep(.12)
  print('WAYPOINT',label,index,vec(car()['position'])[:2],flush=True)
 pedal(0,1,1);wait(lambda:speed()<15,10)
 if not car()['handbrake']:send(op='vehicle',id=identity,action='control',move='handbrake',value=0)
 check(label+' route completed',lambda:speed()<20)

try:
 check('Exactly one connected player',lambda:peers_ready(1),60)
 approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId='TrainHeist');check('Solo train map loads',lambda:state()['run']['loaded'],35)
 send(op='board');time.sleep(.4);send(op='lift');check('One passenger descends',lambda:state()['run']['lift']==2 and state()['run']['passengers']==1,25)
 identity=next(v['id'] for v in state()['vehicles'] if not v['owned']);p=vec(car()['position']);place(0,p[0]-200,p[1]-40,-12505);time.sleep(.3);aim([p[0],p[1],p[2]+70]);send(op='interact');time.sleep(.4)
 play_lock(identity)
 send(op='key',key='Escape',held=True);time.sleep(.1);send(op='key',key='Escape',held=False);time.sleep(.3);aim([p[0],p[1],p[2]+70]);send(op='interact');check('Normal door interaction seats the driver',lambda:car()['seats'][0]==me()['actor'])
 drive([(1000,-18000),(16000,-18000),(16000,-38000),(36000,-38000),(36000,-46000)],'Outbound')
 check('Crossing reached before the train deadline',lambda:state()['heist']['elapsed']<168)
 send(op='heist_fixture',elapsed=168);check('Train brakes for the driven obstacle',lambda:state()['heist']['stopped'],15)
 for c in state()['characters']:
  if c['npc']:send(op='ai_pause',actor=c['actor'],paused=True)
 send(op='vehicle',id=identity,action='control',move='exit',value=0);check('Driver exits the stopped car',lambda:car()['seats'][0]=='None')
 driver=next(c for c in state()['characters'] if c.get('persistentId')==state()['heist']['driver']);send(op='hit',actor=driver['actor'],bone='head',damage=10000)
 box=next(b for b in state()['heistPoints'] if b['role']=='TrainBox' and b['index']==state()['heist']['winningBox']);p=vec(box['position']);place(0,p[0],-46000+math.copysign(20,p[1]+46000),-12385);time.sleep(.3);aim([p[0],p[1],p[2]+40]);send(op='interact');check('Objective bundle appears',lambda:any(p['definition']=='DA_Dynamite' for p in state()['props']))
 loot=next(p for p in state()['props'] if p['definition']=='DA_Dynamite');time.sleep(.4);aim(vec(loot['position']));send(op='interact');check('Objective picked up',lambda:any(s['definition']=='DA_Dynamite' for s in me()['slots']))
 # One real gameplay frame of the lit interior, then return to the same car.
 send(op='look',yaw=180,pitch=0);time.sleep(.3);path=ROOT/'Artifacts/Previews/Player0_game.png';stamp=path.stat().st_mtime if path.exists() else 0;send(op='shot');wait(lambda:path.exists() and path.stat().st_mtime>stamp,20);shutil.copy2(path,ROOT/'.work/HeistQA/game_train_interior.png')
 p=vec(car()['position']);place(0,p[0]-200,p[1]-40,-12505);time.sleep(.4);aim([p[0],p[1],p[2]+70]);send(op='interact');check('Driver returns to the same car',lambda:car()['seats'][0]==me()['actor'])
 drive([(36000,-38000),(16000,-38000),(16000,-18000),(1000,-18000),(1000,-1200),(0,-1200),(0,0)],'Return')
 send(op='lift');check('Solo driver, car and dynamite physically return',lambda:state()['run']['phase']==0 and car()['owned'] and any(s['definition']=='DA_Dynamite' for s in me()['slots']),25)
 completed=True
finally:
 send(op='drive',clear=True)
 for k in ['W','S','A','D','LeftShift']:key(k,False)
 report('heist-solo-route',checks,completed=completed,routeSamples=samples,fixtures='Participant positions and crate/driver diagnostics; analogue pedals/steering through production ServerDrive and manual gear RPCs; no vehicle travel teleport; train wait clock advanced after driving')
