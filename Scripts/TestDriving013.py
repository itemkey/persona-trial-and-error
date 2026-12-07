"""Physical gearbox drag, keyboard driving and stable passenger-frame checks."""
import math,shutil
from phase4_checks import *
checks=[];identity=''
def check(n,p,t=12):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def car(role=0):return next(v for v in state(role)['vehicles'] if v['id']==identity)
def speed():return math.sqrt(sum(x*x for x in vec(car()['velocity'])))*.036
def key(k,v,role=0):send(role,op='key',key=k,held=v,ui=(k=='Q'));time.sleep(.18)
def tap(k,role=0):key(k,True,role);key(k,False,role)
def actor(role):return next(c['actor'] for c in state()['characters'] if not c['npc'] and c['id']==state(role)['localPlayer'])
def seat(role,index):
    p=vec(car()['position']);place(role,p[0]+30,p[1]+(200 if index%2 else -200),p[2]+95);time.sleep(.4);send(op='vehicle',id=identity,action='seat',actor=actor(role),seat=index);check('Seat peer '+str(role),lambda:car()['seats'][index]==actor(role))
def shot(name):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=src.stat().st_mtime_ns if src.exists() else 0;send(op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,10);shutil.copy2(src,ROOT/('Artifacts/Overhaul013/'+name+'.png'))
try:
    check('Four peers ready for car test',lambda:peers_ready(4),45)
    if state()['run']['phase']!=0:
        for role in range(4):
            if me(role).get('casinoTable',-1)>=0:send(role,op='table',table=me(role)['casinoTable'],move='leave',value=0)
        time.sleep(.5);send(op='board');time.sleep(.5);send(op='lift');check('Casino passengers return to hub',lambda:state()['run']['phase']==0,30)
    if not state()['vehicles']:
        place(0,-800,1000,95);time.sleep(.4);send(op='admin_action',action='spawn_car');check('Host can spawn a test car',lambda:bool(state()['vehicles']))
    identity=state()['vehicles'][0]['id'];
    for r in range(4):send(r,op='vehicle',id=identity,action='control',move='exit',value=0)
    time.sleep(.4);send(op='vehicle',id=identity,action='place',x=-1600,y=0,z=50,yaw=0);time.sleep(.7)
    for role in range(4):seat(role,role)
    check('Four physical passengers affect car mass',lambda:abs(car()['mass']-1420)<3)
    tap('N')
    if not car()['engine']:tap('F')
    check('Engine starts',lambda:car()['engine'])
    key('Q',True);check('Q holds the actual clutch',lambda:car()['clutch']>.95)
    text=state()['ui']['panelSize'];g=[float(text.split(a+'=')[1].split()[0]) for a in ['X','Y']];cx,cy=g[0]-175,g[1]-220
    send(op='pointer',action='down',x=cx,y=cy,held=True);time.sleep(.2)
    send(op='pointer',action='move',x=cx-65,y=cy,held=True);time.sleep(.2);send(op='pointer',action='move',x=cx-65,y=cy-48,held=True)
    check('Mouse drag engages first gear',lambda:car()['gear']==1)
    send(op='pointer',action='up',x=cx-65,y=cy-48,held=False);key('W',True)
    if car()['handbrake']:tap('SpaceBar')
    key('Q',False);check('Clutch releases smoothly and chassis moves',lambda:car()['clutch']<.1 and speed()>5,8)
    time.sleep(2);first=speed();rpm_first=car()['rpm'];shot('driver_dashboard')
    key('LeftShift',True);tap('Two');key('LeftShift',False);check('Second gear engages',lambda:car()['gear']==2);time.sleep(2);second=speed()
    check('Second gear has a clearly higher road speed',lambda:second>first*1.25,2)
    # Samples on a remote peer measure the body in the moving car's frame.
    offsets=[]
    for _ in range(14):
        s=state(1);c=next(c for c in s['characters'] if not c['npc'] and c['id']==s['localPlayer']);p=vec(c['pelvis']);v=next(v for v in s['vehicles'] if v['id']==identity);at=vec(v['position']);yaw=math.radians(float(v['rotation'].split('Y=')[1].split()[0]));dx,dy=p[0]-at[0],p[1]-at[1];offsets.append((dx*math.cos(yaw)+dy*math.sin(yaw),-dx*math.sin(yaw)+dy*math.cos(yaw),p[2]-at[2]));time.sleep(.07)
    spread=max(max(p[i] for p in offsets)-min(p[i] for p in offsets) for i in range(3));checks.append(dict(check='Remote seated body stays stable in car coordinates',passed=spread<12,spread_cm=spread));assert spread<12,spread
    key('W',False);key('S',True);check('Foot brake stops car',lambda:speed()<1.5,12);key('S',False);tap('SpaceBar');tap('N')
    tap('E');check('E exits driver seat while passengers stay seated',lambda:car()['seats'][0]=='None' and all(car()['seats'][i]==actor(i) for i in [1,2,3]))
    for role in [1,2,3]:tap('E',role)
    check('All passengers can exit with E',lambda:all(s=='None' for s in car()['seats']))
finally:
    for k in ['Q','W','S','LeftShift']:send(op='key',key=k,held=False,ui=(k=='Q'))
    report('driving013',checks,fixtures=['Host-created car','Participant and parked car placement'],first_kmh=locals().get('first'),second_kmh=locals().get('second'),samples=locals().get('offsets',[]))
