"""Actual chairs, pointer buttons, public inspections and Shift on 1/2/4 peers."""
import argparse,re
from session016_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();N=args.players;checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def public(r=0):return state(r)['tableUI']['publicInspect']
def peek(r=0):return state(r)['tableUI']['inspect']
def ordinary_exit(index):
    for r in range(N):
        if me(r)['casinoTable']==index:click('leave',r);check('Exit restores control peer '+str(r),lambda r=r:me(r)['casinoTable']==-1)
def short_result(r=0):return any(v in view(r)['status'] for v in ['Победа','Проигрыш','Ничья']) and 'results' not in [b['action'] for b in buttons(r)]
try:
    check('All peers ready',lambda:peers_ready(N),70);enter(N)
    for r in range(N):
        if me(r)['casinoTable']>=0:click('leave',r)
    reset()
    for r in range(N):send(r,op='clear_inventory');time.sleep(.2);give(400,r);sit(r,seat=r)
    check('Poker alone offers two modes',lambda:'choose' in [b['action'] for b in buttons()])
    click('choose');click('select_mode',value=0)
    check('Choosing never starts or debits a hand',lambda:tab()['phase']==0 and all(coins(r)==400 for r in range(N)))
    for r in range(N):click('start',r)
    check('Holdem actions ready',lambda:tab()['phase']==2,35)
    drive_hand(list(range(N)),stop=lambda:any(c['owner']=='BOARD' for c in state()['cardFaces']))
    check('Physical flop is present',lambda:len([c for c in state()['cardFaces'] if c['owner']=='BOARD'])>=3)
    for r in range(N):
        touch(owncard(r),r);check('Own hand opens peer '+str(r),lambda r=r:peek(r));click('inspect',r)
        check('Own and public cards visible together peer '+str(r),lambda r=r:peek(r) and public(r) and len(state(r)['tableUI']['preview'])>=3)
        check('Enlarged public cards never use hidden faces peer '+str(r),lambda r=r:all(x['mesh']!='SM_Card_Back' for x in state(r)['tableUI']['preview']))
        screenshot('holdem-both-%dp-peer%d'%(N,r),r)
        before=me(r)['view'];mouse(dict(x=720,y=220),'move',r=r);send(r,op='key',key='LeftShift',held=True,ui=True);check('Shift enters look peer '+str(r),lambda r=r:state(r)['tableUI']['look'])
        mouse(dict(x=750,y=240),'move',r=r);mouse(dict(x=720,y=220),'move',r=r);send(r,op='key',key='LeftShift',held=False,ui=True);check('Shift release restores interaction peer '+str(r),lambda r=r:not state(r)['tableUI']['look'])
        check('Look does not drop inspections peer '+str(r),lambda r=r:peek(r) and public(r) and 'Shift' in state(r)['tableUI']['hint'])
        key('Escape',r);check('Escape first lowers own cards peer '+str(r),lambda r=r:not peek(r) and public(r) and me(r)['casinoTable']==0)
        key('Escape',r);check('Escape then closes public cards peer '+str(r),lambda r=r:not public(r) and me(r)['casinoTable']==0)
    drive_hand(list(range(N)));check('Holdem outcome directly readable',lambda:all(short_result(r) for r in range(N)))
    screenshot('holdem-result-%dp'%N);ordinary_exit(0)
    # Existing draw mode retains the same lifecycle and physical hand.
    reset()
    for r in range(N):give(200,r);sit(r,seat=r)
    click('choose');click('select_mode',value=1)
    for r in range(N):click('start',r)
    drive_hand(list(range(N)));check('Draw outcome uses same compact panel',lambda:tab()['phase']==4 and all(short_result(r) for r in range(N)))
    for r in range(N):
        if next(b for b in buttons(r) if b['action']=='inspect')['enabled']:
            click('inspect',r);check('Draw inspects one readable public hand, not an overlapping row peer '+str(r),lambda r=r:public(r) and len(state(r)['tableUI']['preview'])==5)
    ordinary_exit(0)
    for index,game in [(4,'blackjack'),(1,'dice'),(2,'roulette')]:
        reset()
        for r in range(N):give(100,r);sit(r,index,seat=r)
        check(game+' has no redundant mode picker',lambda:all('choose' not in [b['action'] for b in buttons(r)] for r in range(N)))
        if game=='roulette':
            for r in range(N):
                click('bet',r);check('Roulette enlarged field opens peer '+str(r),lambda r=r:public(r) and len(state(r)['tableUI']['preview'])==3)
                cell=next(c for c in state(r)['tableUI']['rouletteCells'] if c['value']==37+r);touch(cell,r);check('Physical enlarged cell chooses bet peer '+str(r),lambda r=r:view(r)['betChoice']==37+r and tab(2)['phase']==0)
            screenshot('roulette-bets-%dp'%N)
        for r in range(N):click('start',r)
        check(game+' starts explicitly',lambda:tab(index)['phase']!=0,25)
        if game=='blackjack':
            check('Dealer opening card dealt',lambda:tab(4)['phase']==2,30)
            for r in range(N):
                click('inspect',r);touch(owncard(r),r);check('Dealer and own hand together peer '+str(r),lambda r=r:peek(r) and public(r))
                check('Dealer hidden card remains a back peer '+str(r),lambda r=r:sum(x['mesh']=='SM_Card_Back' for x in state(r)['tableUI']['preview'])==1)
            screenshot('blackjack-turn-%dp'%N)
        drive_hand(list(range(N)),index);check(game+' outcome inline',lambda:all(short_result(r) for r in range(N)))
        if game=='dice':
            for r in range(N):
                click('inspect',r);check('Own and dealer dice readable peer '+str(r),lambda r=r:public(r) and len(state(r)['tableUI']['preview'])==4)
                floor=vec(tab(1)['position'])[2]+82.2
                check('All six rotated die faces stay above felt peer '+str(r),lambda r=r,floor=floor:all(vec(o['bottom'])[2]>=floor-.05 for o in state(r)['tableObjects'] if o['role']=='Die' and o['table']==1))
        if game=='blackjack':check('Dealer cards revealed on the table at result',lambda:all(x['mesh']!='SM_Card_Back' for x in state()['tableUI']['preview']))
        if game=='roulette':check('Roulette result number directly visible',lambda:str(view()['wheelResult']) in view()['status'])
        screenshot(game+'-result-%dp'%N);ordinary_exit(index)
    send(op='save');check('No save error',lambda:not state()['saveError'])
finally:report('casino016-%dp'%N,checks,fixtures=['Admin chips, casino entry, approach positioning and explicit table resets. Chairs, games, betting, inspections and exits use pointer/key input.'])
