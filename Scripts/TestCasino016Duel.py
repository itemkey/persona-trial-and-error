"""Duel turns are visible before consequences; outcome fixtures are explicit."""
import argparse
from session016_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();N=args.players;checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Peers ready',lambda:peers_ready(N),60);enter(N);reset()
    for r in range(N):give(50,r);sit(r,3,seat=r)
    check('Lethal risk shown before any wager',lambda:all('гибель' in view(r)['status'] for r in range(N)))
    for r in range(N):click('start',r)
    wait(lambda:tab(3)['phase']==2,25)
    for _ in range(N):
        r=next(r for r in range(N) if view(r)['turn'] and view(r)['stage']=='Actions');send(op='table',table=3,move='fixture',value=1,danger=True);time.sleep(.2);click('next',r)
        check('Player blank visibly waits for dealer peer '+str(r),lambda r=r:'ход дилера' in view(r)['status'] and view(r)['stage']=='Executing',3)
        check('Dealer response disables repeated trigger peer '+str(r),lambda r=r:not next(b for b in buttons(r) if b['action']=='next')['enabled'],2)
        wait(lambda:tab(3)['phase']==4 or not view(r)['turn'],10)
    check('Dealer loss settles without executing winners',lambda:tab(3)['phase']==4 and all('Победа' in view(r)['status'] and not me(r)['dead'] for r in range(N)))
    screenshot('duel-win-%dp'%N)
    for r in range(N):click('leave',r)
    if N==1:
        reset();give(30);sit(index=3,seat=0);click('start');wait(lambda:tab(3)['phase']==2);send(op='table',table=3,move='fixture',value=0,danger=True);time.sleep(.2);click('next')
        check('Loss announced while player is still alive',lambda:'Проигрыш' in view()['status'] and not me()['dead'],2);screenshot('duel-before-shot')
        check('Shot clears seat and returns the defeated solo group to hub',lambda:me()['casinoTable']==-1 and state()['run']['phase']==0 and coins()==0,12)
finally:report('casino016-duel-%dp'%N,checks,fixtures=['Admin chips and approach positions. Danger=1 fixture makes the dealer lose; danger=0 verifies the announced lethal consequence. All turns use actual panel clicks.'])
