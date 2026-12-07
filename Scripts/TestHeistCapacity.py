"""Four occupied seats/cargo on the lift, own-car rules and four-car limit."""
from phase4_checks import *
from lock013_checks import play_lock
checks=[];completed=False
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def owned():return next(v for v in state()['vehicles'] if v['id']==identity)
def actor(i):return next(c['actor'] for c in state()['characters'] if not c['npc'] and c['id']==state(i)['localPlayer'])
def choose(trial):
 approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId=trial);check(trial+' streamed to all peers',lambda:all(state(i)['run']['loaded'] for i in range(4)),35)
def corners(z):
 for i in range(4):place(i,-220 if i<2 else 220,-220 if i%2==0 else 220,z)
 time.sleep(.5)
try:
 reconnect_peers(4)
 check('Four connected participants',lambda:peers_ready(4),35)
 identity=next(v['id'] for v in state()['vehicles'] if v['owned']);cargo=owned()['cargo']
 baseline=len(state()['vehicles'])
 for i in range(4):
  if actor(i) not in {s for v in state()['vehicles'] for s in v['seats']}:place(i,-700-i*100,-1000,95)
 time.sleep(.3)
 for i in range(4):send(i,op='vehicle',id='',action='control',move='exit',value=0)
 check('All riders start outside the car',lambda:all(s=='None' for v in state()['vehicles'] for s in v['seats']))
 for i in range(4):place(i,-700-i*100,-1000,95)
 for i,v in enumerate(state()['vehicles']):
  if v['id']!=identity:send(op='vehicle',id=v['id'],action='place',x=-2500,y=2000+i*650,z=50,yaw=0)
 choose('Bank');send(op='vehicle',id=identity,action='place',x=0,y=0,z=50,yaw=0);time.sleep(.7)
 check('Car has settled before boarding',lambda:sum(x*x for x in vec(owned()['velocity']))<625 and all(w['contact'] for w in owned()['wheels']))
 for i in range(4):
  p=vec(owned()['position']);place(i,p[0]+30,p[1]+(210 if i%2 else -210),p[2]+95);time.sleep(.3);send(op='vehicle',id=identity,action='seat',actor=actor(i),seat=i)
  check('Boarded seat '+str(i),lambda i=i:owned()['seats'][i]==actor(i))
 check('Four seats occupied',lambda:all(x!='None' for x in owned()['seats']))
 send(op='lift');check('Occupied car descends',lambda:state()['run']['lift']==2,25)
 check('Bank does not issue a second car',lambda:len(state()['vehicles'])==baseline)
 check('Passengers move once with the car',lambda:all(abs(vec(c['position'])[2]-vec(owned()['position'])[2])<180 for c in state()['characters'] if not c['npc'] and not c['offline']))
 send(op='lift');check('Same car, four passengers and cargo return',lambda:state()['run']['phase']==0 and owned()['owned'] and owned()['cargo']==cargo and all(x!='None' for x in owned()['seats']),25)
 for i in range(4):send(i,op='vehicle',id=identity,action='control',move='exit',value=0)
 check('All passengers exit the returned car',lambda:all(x=='None' for x in owned()['seats']))
 choose('TrainHeist');corners(95);send(op='lift');time.sleep(.5)
 check('Own car cannot depart for the train',lambda:state()['run']['lift']==0)
 send(op='vehicle',id=identity,action='place',x=-2000,y=0,z=50,yaw=0);time.sleep(.5);send(op='lift');check('Train departs after leaving own car in hub',lambda:state()['run']['lift']==2,25)
 stolen=next(v for v in state()['vehicles'] if not v['owned']);p=vec(stolen['position']);place(0,p[0]+130,p[1],-12505);time.sleep(.4);send(op='vehicle',id=stolen['id'],action='panel');time.sleep(.4)
 play_lock(stolen['id'])
 send(op='heist_fixture',ownedCars=4);check('Capacity fixture creates exactly four owned identities',lambda:len([v for v in state()['vehicles'] if v['owned']])==4)
 corners(-12505);send(op='vehicle',id=stolen['id'],action='place',x=0,y=0,z=-12550,yaw=0);time.sleep(.7);send(op='lift');time.sleep(.5)
 check('Full hub rejects a fifth car',lambda:state()['run']['lift']==2 and len(state()['vehicles'])==5)
 send(op='vehicle',id=stolen['id'],action='place',x=0,y=-1000,z=-12550,yaw=0);time.sleep(.5);send(op='lift');check('Players can leave the extra car behind',lambda:state()['run']['phase']==0 and len(state()['vehicles'])==4,25)
 ids={v['id'] for v in state()['vehicles']};slot=state()['sector'];old=state()['localPlayer'];send(op='save');time.sleep(.4);send(op='load_sector',slot=slot)
 check('Four owned cars restore without copies',lambda:state()['localPlayer']!=old and bool(me()) and len(state()['vehicles'])==4 and {v['id'] for v in state()['vehicles']}==ids,35)
 completed=True
finally:report('heist-capacity',checks,completed=completed,fixtures='Participant/car positions and opt-in four-owned-car capacity setup; production seats, lift, hacking, ownership and persistence')
