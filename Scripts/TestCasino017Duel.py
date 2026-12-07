"""Physical gun pickup, manual target, tension, return, persistence and exit."""
import argparse
from session017_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);N=p.parse_args().players;checks=[]
def check(n,test,t=20):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def ui(r=0):return state(r)['tableUI']
def stage(r=0):return view(r)['duelStage']
def aimfire(r):
    at=target('dealer',3,r);mouse(at,'move',r=r);time.sleep(.3);send(r,op='pointer',x=at['x'],y=at['y'],action='down',held=True);time.sleep(.05);send(r,op='pointer',x=at['x'],y=at['y'],action='up',held=False)
try:
    check('Peers ready',lambda:peers_ready(N),60);cursor_synthesis(N,False);enter(N);reset()
    for r in range(N):give(80,r);sit(r,3,seat=r)
    for r in range(N):click('start',r)
    check('Duel has a ready turn',lambda:tab(3)['phase']==2,30)
    for _ in range(N):
        wait(lambda:any(view(r)['turn'] and view(r)['stage']=='Actions' for r in range(N)),30);r=next(r for r in range(N) if view(r)['turn'] and view(r)['stage']=='Actions')
        check('Resting revolver stays above the felt peer '+str(r),lambda r=r:all(vec(o['bottom'])[2]>=vec(tab(3)['position'])[2]+82.1 for o in state(r)['tableObjects'] if o['role']=='DuelGun' and o['table']==3))
        # A prescribed blank then a prescribed player hit; no chance/loot claim.
        send(op='table',table=3,move='fixture',value=5,danger=True);time.sleep(.2)
        if r==0:send(op='record',seconds=12,fps=6);wait(lambda:state()['recording']);motion=Path(state()['captureDirectory'])
        click('next',r)
        check('Pickup is a distinct physical stage peer '+str(r),lambda r=r:stage(r)==1,2)
        check('Player can aim without firing on pickup peer '+str(r),lambda r=r:stage(r)==2 and not ui(r)['waiting'],5)
        check('Only one physical revolver exists peer '+str(r),lambda r=r:sum(o['role']=='DuelGun' and o['table']==3 for o in state(r)['tableObjects'])==1)
        mouse(dict(x=1800,y=120),'move',r=r);touch(dict(x=1800,y=120),r);check('A click away from the dealer is rejected without using a round peer '+str(r),lambda r=r:stage(r)==2 and 'Наведитесь' in ui(r)['feedback'])
        mouse(target('dealer',3,r),'move',r=r);time.sleep(.4);screenshot('duel-aim-%dp-peer%d'%(N,r),r);aimfire(r)
        check('Manual shot starts the firing animation peer '+str(r),lambda r=r:stage(r)==3,2)
        check('Blank returns the gun to the table peer '+str(r),lambda r=r:stage(r)==4,3)
        check('Dealer picks up the same physical gun peer '+str(r),lambda r=r:stage(r)==5,3)
        check('Dealer holds an aimed pause before firing peer '+str(r),lambda r=r:stage(r)==6,3);screenshot('duel-dealer-aim-%dp-peer%d'%(N,r),r)
        check('Dealer returns after a blank peer '+str(r),lambda r=r:stage(r)==8,5)
        check('A new pickup is required after dealer return peer '+str(r),lambda r=r:stage(r)==0 and view(r)['turn'],4)
        if r==0:
            wait(lambda:not state()['recording'],16);out=ROOT/'Artifacts/Casino017'/('DuelMotion-%dp'%N);out.mkdir(parents=True,exist_ok=True)
            for f in motion.glob('Frame_*.png'):shutil.copy2(f,out/f.name)
            shutil.copy2(motion/'frames.json',out/'frames.json');check('Pickup, aiming, shot and return transitions recorded',lambda:len(json.loads((out/'frames.json').read_bytes())['times'])>=30)
        send(op='table',table=3,move='fixture',value=2,danger=True);time.sleep(.2);click('next',r);wait(lambda:stage(r)==2,5)
        if r==0:
            before_hand=view(r)['hand'];before_coins=coins(r);send(op='save');send(op='load');check('Held gun restores without a shot or new wager',lambda:stage(r)==2 and view(r)['game']=='russian' and view(r)['hand']==before_hand and coins(r)==before_coins,30)
        aimfire(r);check('The aimed player hit settles that duel',lambda r=r:tab(3)['phase']==4 or not view(r)['turn'],8)
    check('All winning duelists remain alive',lambda:tab(3)['phase']==4 and all('Победа' in view(r)['status'] and not me(r)['dead'] for r in range(N)),10)
    screenshot('duel-result-%dp'%N);leave_all(N,3)
    if N==1:
        reset();give(40);sit(index=3,seat=0);click('start');wait(lambda:tab(3)['phase']==2,20)
        send(op='table',table=3,move='fixture',value=1,danger=True);time.sleep(.2);click('next');wait(lambda:stage()==2,5);aimfire(0)
        check('Dealer visibly aims before a lethal outcome',lambda:stage()==6 and not me()['dead'],6);screenshot('duel-danger-before-shot')
        check('Defeated solo player exits through the normal defeat flow',lambda:me()['casinoTable']==-1 and state()['run']['phase']==0,30)
finally:
    cursor_synthesis(N,True);report('casino017-duel-%dp'%N,checks,fixtures=['Admin chips, casino entry and approach. Prescribed danger values test blank/hit branches. All pickups and shots use actual UI pointer targets. Save/load mid-aim is explicit.'])
