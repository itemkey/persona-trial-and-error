"""Space must toggle the driver's handbrake once, never jump a seated body."""
import argparse,math
from phase4_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tap(k,r=0):send(r,op='key',key=k,held=True);time.sleep(.12);send(r,op='key',key=k,held=False);time.sleep(.35)
try:
    check('Peers connected',lambda:peers_ready(args.players),45)
    if state()['run']['phase']!=0:
        for r in range(args.players):
            if me(r).get('casinoTable',-1)>=0:send(r,op='table',table=me(r)['casinoTable'],move='leave')
        time.sleep(.5);send(op='board');time.sleep(.4);send(op='lift');check('Passengers returned to hub',lambda:state()['run']['phase']==0,35)
    place(0,-800,1000,95);time.sleep(.4);send(op='admin_action',action='spawn_car');check('Diagnostic test car exists',lambda:bool(state()['vehicles']))
    identity=state()['vehicles'][-1]['id']
    def car():return next(v for v in state()['vehicles'] if v['id']==identity)
    send(op='vehicle',id=identity,action='place',x=-1600,y=0,z=50,yaw=0);time.sleep(.7)
    for r in range(args.players):
        actor=next(c['actor'] for c in state()['characters'] if not c['npc'] and c['id']==state(r)['localPlayer']);pos=vec(car()['position']);place(r,pos[0]+30,pos[1]+(200 if r%2 else -200),pos[2]+95);time.sleep(.3);send(op='vehicle',id=identity,action='seat',actor=actor,seat=r)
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
    for r in range(args.players):tap('E',r)
    check('E exits all vehicle seats',lambda:all(car()['seats'][r]=='None' for r in range(args.players)))
    time.sleep(.5);z=vec(me()['position'])[2];send(op='key',key='SpaceBar',held=True);time.sleep(.16)
    check('Space still jumps on foot',lambda:vec(me()['position'])[2]>z+10,3);send(op='key',key='SpaceBar',held=False)
finally:report('space014-%dp'%args.players,checks,fixtures=['Host admin car','Diagnostic participant and car positioning'])
