"""Physical no-limit save/reconnect, no re-deal, request replay and cashout."""
import argparse
from tableplay014_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=2);args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def faces():return sorted((c['owner'],c['index'],c['private']) for c in state()['cardFaces'] if c['table']==0)
try:
    check('Peers connected',lambda:args.players>=2 and peers_ready(args.players),60)
    for r in range(args.players):
        if me(r)['casinoTable']>=0:tap('E',r)
    check('Poker lobby available',lambda:tab()['phase']==0,40)
    for r in [0,1]:
        give(400,r);sit(r);drag('Pocket','rack',r)
        check('Buy-in accepted peer '+str(r),lambda:participant(r)['stack']==100)
    click('ModeHoldem');check('Holdem selected by physical mode card',lambda:tab()['game']=='holdem')
    total=sum(coins(r)+participant(r)['stack'] for r in [0,1])
    for r in [0,1]:click('Deck',r)
    check('Live hand started',lambda:tab()['phase']==2,20)
    identity=tab()['round'];secret=faces();inventory=[coins(r) for r in [0,1]];balances=[participant(r)['stack'] for r in [0,1]];slot=state()['sector'];old=state()['localPlayer']
    send(op='save');time.sleep(.4);send(op='load_sector',slot=slot)
    check('Same hand restored',lambda:state()['localPlayer']!=old and bool(me()) and len(state()['tables'])==5 and tab()['round']==identity and tab()['phase']==2,50);reconnect_peers(args.players)
    check('Both seats and pointer controls restored',lambda:all(me(r)['casinoTable']==0 and 'tableUI' in state(r) for r in [0,1]),20)
    check('Closed cards unchanged after load',lambda:faces()==secret)
    check('Inventory and live stacks not charged twice',lambda:[coins(r) for r in [0,1]]==inventory and [participant(r)['stack'] for r in [0,1]]==balances)
    check('Guest receives no opponents private faces',lambda:all(c['private']<0 for c in state(1)['cardFaces'] if c['owner']!=me(1)['persistentId'] and c['public']<0))
    r=next(r for r in [0,1] if participant(r)['seat']==tab()['turn']);previous=participant(r)['contribution'];drag('Bankroll','wager',r,amount=35)
    check('Real wheel chooses 35 additional chips',lambda:participant(r)['contribution']==previous+35)
    finish([0,1]);check('Restored hand settles once',lambda:tab()['phase']==4)
    check('PvP chips conserved after reloaded settlement',lambda:sum(coins(r)+participant(r)['stack'] for r in [0,1])==total)
    check('Lobby returns',lambda:tab()['phase']==0,12)
    before=[coins(r)+participant(r)['stack'] for r in [0,1]];seq=state()['tableUI']['view']['request'];rev=tab()['revision']
    send(op='table_packet',table=0,hand='',revision=rev,request=seq,role='Pocket',index=0,amount=100,x=-120,y=45,z=82.2);time.sleep(.5)
    check('Duplicate packet consumed by the running game',lambda:not (DIAG/'Player0.command').exists())
    check('Replayed physical request cannot spend again',lambda:[coins(r)+participant(r)['stack'] for r in [0,1]]==before)
    for r in [0,1]:tap('E',r)
    check('Safe exit returns saved stacks once',lambda:all(me(r)['casinoTable']==-1 and coins(r)==before[r] for r in [0,1]))
finally:report('tableplay014-persistence-%dp'%args.players,checks,fixtures=['Admin chips','Participant placement','Duplicate packet replay'],tables=state().get('tables',[]))
