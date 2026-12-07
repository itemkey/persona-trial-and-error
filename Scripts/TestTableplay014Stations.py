"""All seat exits and non-poker physical actions. Funds/positions are fixtures."""
import argparse
from tableplay014_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=2);args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Peers connected',lambda:peers_ready(args.players),60)
    for r in range(args.players):
        if me(r)['casinoTable']>=0:tap('E',r)
    for index in [0,4,1,2,3]:
        for seat in range(4):
            sit(0,index,seat);check('Usable physical seat %d/%d'%(index,seat),lambda:me()['casinoTable']==index and len(state().get('casinoButtons',[]))==0)
            tap('E');check('Safe exit %d/%d'%(index,seat),lambda:me()['casinoTable']==-1 and -12530<vec(me()['position'])[2]<-12490)
    if coins()<200:give(200)
    sit(0,4,0);click('Deck',index=4);check('Blackjack starts at the deck',lambda:tab(4)['phase']==2,18)
    click('Hand',index=4);check('Clicking the visible hand stands in blackjack',lambda:tab(4)['phase']==4,12);shot('blackjack-world');tap('E')
    sit(0,1,0);drag('Pocket','wager',index=1);check('Physical dice stake enters round',lambda:tab(1)['phase']==2,15)
    drag('DiceCup','wager',index=1);check('Throwing dice completes the roll',lambda:tab(1)['phase']==4,15);shot('dice-world');tap('E')
    sit(0,2,0);drag('Pocket',obj('RouletteLayout',index=2),index=2);check('A chip on the roulette layout starts the wheel',lambda:tab(2)['phase']>0,15)
    check('Roulette finishes its physical spin',lambda:tab(2)['phase']==4,20);shot('roulette-world');tap('E')
    # Outcome fixture avoids killing the acceptance driver before exit/save checks.
    sit(0,3,0);drag('Pocket','wager',index=3);check('Russian roulette physical duel begins',lambda:tab(3)['phase']==2,15)
    send(op='table',table=3,move='fixture',value=1,danger=True);time.sleep(.25);click('DuelGun',index=3)
    check('Physical trigger advances the dealer duel',lambda:tab(3)['phase']==4,12);tap('E')
    check('Test driver alive after explicit outcome fixture',lambda:not me()['dead'])
    send(op='save');check('Stations save cleanly',lambda:not state()['saveError'])
finally:report('tableplay014-stations-%dp'%args.players,checks,fixtures=['Admin chips','Participant placement','Dealer-loss fixture in Russian roulette only'],tables=state().get('tables',[]))
