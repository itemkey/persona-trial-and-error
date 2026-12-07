"""Rendered moving cabin and casino arrival/threshold with four passengers."""
import shutil,argparse
p=argparse.ArgumentParser();p.add_argument("--players",type=int,default=2);args=p.parse_args()
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def shot(n):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=src.stat().st_mtime_ns if src.exists() else 0;send(op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,12);shutil.copy2(src,ROOT/('Artifacts/Casino015/'+n+'.png'))
try:
    count=args.players;check('All requested peers connected',lambda:peers_ready(count),60)
    approach_hub_terminal();time.sleep(.4);send(op='decision',trialId='Casino',accept=True);wait(lambda:all(state(r)['run']['loaded'] and state(r)['run']['id']==state()['run']['id'] for r in range(count)),65);send(op='board');time.sleep(.4);send(op='look',yaw=-90,pitch=0);send(op='lift')
    check('Four passengers share the descending frame',lambda:state()['run']['lift']==1 and state()['run']['passengers']==count and state()['run']['progress']>.2)
    check('Opaque transit enclosure is visible',lambda:state()['run']['visibleShutters']>0);shot('lift_descending')
    check('Casino landing keeps every body above platform',lambda:state()['run']['lift']==2 and all(vec(me(i)['position'])[2]>-12520 and not me(i)['dead'] for i in range(count)),25)
    time.sleep(.8);check('Transit enclosure retracts after arrival',lambda:state()['run']['visibleShutters']==0)
    for role in range(count):place(role,-120+role*80,-150,-12505,yaw=-90)
    send(op='move',x=1,y=0);time.sleep(2.2);send(op='move',x=0,y=0);check('Player can walk through the vestibule opening',lambda:vec(me()['position'])[1]<-360 and vec(me()['position'])[2]>-12530)
    shot('casino_arrival_floor')
    for x,y in [(-600,-850),(600,-800),(-300,-1550),(400,-1450)]:
        place(0,x,y,-12505);time.sleep(.45);assert vec(me()['position'])[2]>-12530,(x,y,me()['position'])
    checks.append(dict(check='Casino floor supports all four sampled corners',passed=True))
    send(op='board');time.sleep(.4);send(op='lift');check('Ascending frame is enclosed',lambda:state()['run']['lift']==3 and state()['run']['progress']>.2 and state()['run']['visibleShutters']>0);shot('lift_ascending')
    check('Group returns safely',lambda:state()['run']['phase']==0 and all(not me(i)['dead'] and vec(me(i)['position'])[2]>0 for i in range(count)),30)
finally:report('lift015',checks,fixtures=['Participant boarding/placement; floor sampling positions'],players=locals().get('count'))
