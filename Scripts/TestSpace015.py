"""Space must toggle the driver's handbrake once, never jump a seated body."""
import argparse,math
from phase4_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tap(k,r=0):send(r,op='key',key=k,held=True);time.sleep(.12);send(r,op='key',key=k,held=False);time.sleep(.35)
try:
    check('Peers connected',lambda:peers_ready(args.players),45)
    check('Participants alive',lambda:all(not me(r)['dead'] for r in range(args.players)))
    if state()['run']['phase']!=0:
        for r in range(args.players):
            if me(r).get('casinoTable',-1)>=0:send(r,op='table',table=me(r)['casinoTable'],move='leave')
        time.sleep(.5);send(op='board');time.sleep(.4);send(op='lift');check('Passengers returned to hub',lambda:state()['run']['phase']==0,35)
    place(0,-800,1000,95);time.sleep(.4);send(op='admin_action',action='spawn_car');check('Diagnostic test car exists',lambda:bool(state()['vehicles']))
    identity=state()['vehicles'][-1]['id']
    def car():return next(v for v in state()['vehicles'] if v['id']==identity)
    check('Spawned car settles before seating',lambda:math.sqrt(sum(v*v for v in vec(car()['velocity'])))<10,25)
    for r in range(args.players):
        actor=next(c['actor'] for c in state()['characters'] if not c['npc'] and c['id']==state(r)['localPlayer']);pos=vec(car()['position']);angle=math.radians(float(car()['rotation'].split('Y=')[1].split()[0]));side=1 if r%2 else -1
        def at(x,y):return [pos[0]+x*math.cos(angle)-y*math.sin(angle),pos[1]+x*math.sin(angle)+y*math.cos(angle),95]
        stage=at(380,side*280);place(r,*stage);wait(lambda:math.dist(vec(me(r)['position']),stage)<4,15);time.sleep(.6)
        target=at(40 if r<2 else -65,side*178);yaw=math.degrees(angle)+(-90 if side>0 else 90);place(r,*target,yaw=yaw,pitch=-32)
        wait(lambda:math.dist(vec(me(r)['position']),target)<4,15);time.sleep(.8);tap('E',r)
        check('Seat entered with E peer '+str(r),lambda:car()['seats'][r]==actor)
    check('Requested seats occupied',lambda:all(car()['seats'][r]!='None' for r in range(args.players)))
    def seated_clients():
        host=state()['characters']
        for r in range(args.players):
            local=me(r);vehicle=next(v for v in state(r)['vehicles'] if v['id']==identity)
            authoritative=next(c for c in host if not c['npc'] and c['id']==local['id'])
            if vehicle['seats'][r]!=local['actor'] or math.dist(vec(local['position']),vec(authoritative['position']))>2:return False
        return True
    check('Every client has completed the seat attachment',seated_clients)
    def relative(r):
        vehicle=next(v for v in state(r)['vehicles'] if v['id']==identity)
        return [p-c for p,c in zip(vec(me(r)['position']),vec(vehicle['position']))]
    start=[relative(r) for r in range(args.players)];brake=car()['handbrake'];tap('SpaceBar')
    check('Space toggles driver handbrake exactly once',lambda:car()['handbrake']!=brake);time.sleep(.5)
    check('Driver remains fixed to seat after Space',lambda:math.dist(relative(0),start[0])<8)
    for r in range(1,args.players):tap('SpaceBar',r)
    check('Passenger Space does not change handbrake',lambda:car()['handbrake']!=brake)
    check('Passengers remain in their seat frame',lambda:all(math.dist(relative(r),start[r])<8 for r in range(args.players)))
    tap('SpaceBar');check('Second press restores handbrake',lambda:car()['handbrake']==brake)
    for r in range(args.players):
        send(r,op='jump',held=True);time.sleep(.4);send(r,op='jump',held=False)
    check('Direct character jump cannot move a seated body',lambda:all(not me(r)['falling'] and math.dist(relative(r),start[r])<8 for r in range(args.players)))
    send(op='key',key='SpaceBar',held=True,ui=True);time.sleep(1.2);send(op='key',key='SpaceBar',held=False,ui=True)
    check('Slate keyboard Space toggles once while held',lambda:car()['handbrake']!=brake)
    check('Slate keyboard Space also preserves the seat frame',lambda:math.dist(relative(0),start[0])<8)
    send(op='key',key='SpaceBar',held=True,ui=True);time.sleep(.12);send(op='key',key='SpaceBar',held=False,ui=True);time.sleep(.4)
    check('Second Slate press restores the brake',lambda:car()['handbrake']==brake)
    for r in range(args.players):tap('E',r)
    check('E exits all vehicle seats',lambda:all(car()['seats'][r]=='None' for r in range(args.players)))
    time.sleep(.5);z=vec(me()['position'])[2];send(op='key',key='SpaceBar',held=True);time.sleep(.16)
    check('Space still jumps on foot',lambda:vec(me()['position'])[2]>z+10,3);send(op='key',key='SpaceBar',held=False)
finally:report('space015-%dp'%args.players,checks,fixtures=['Host admin car','Participant approach positions; car stays at normal admin spawn and seats use E'])
