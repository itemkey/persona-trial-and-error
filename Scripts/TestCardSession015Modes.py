"""Each existing non-poker station uses the same explicit seat/start/action/exit flow."""
from session015_checks import *
checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Host ready',lambda:bool(me()));enter(1)
    for index,game in [(4,'blackjack'),(1,'dice'),(2,'roulette'),(3,'russian')]:
        send(op='clear_inventory');time.sleep(.25);give(200);sit(index=index,seat=0)
        check(game+' sitting is not a wager',lambda:coins()==200 and tab(index)['phase']==0)
        click('choose');check(game+' mode dialog',lambda:state()['tableUI']['dialog']=='choose');click('select_mode',value=0)
        check(game+' choice does not deal',lambda:view()['game']==game and tab(index)['phase']==0 and coins()==200)
        click('rules');key('Escape');check(game+' rules close before leaving',lambda:state()['tableUI']['dialog']=='' and me()['casinoTable']==index)
        if game=='roulette':click('bet');click('select_bet',value=37);check('Roulette colour chosen without starting',lambda:view()['betChoice']==37 and tab(index)['phase']==0)
        click('start');check(game+' explicit start',lambda:tab(index)['phase']!=0,20)
        if game=='blackjack':
            check('Blackjack turn',lambda:view()['turn'] and view()['stage']=='Actions',25);screenshot('blackjack-turn');click('hit');time.sleep(.9)
        if game=='roulette':screenshot('roulette-playing')
        if game=='russian':
            check('Russian duel ready before outcome fixture',lambda:tab(index)['phase']==2,15);send(op='table',table=index,move='fixture',value=1,danger=True);time.sleep(.4)
        finish([0],index);check(game+' completed through the panel',lambda:tab(index)['phase']==4,20);screenshot(game+'-result')
        if not me()['dead']:
            click('results');key('Escape');click('leave');check(game+' leave restores on-foot state',lambda:me()['casinoTable']==-1)
        else:check('Lethal Russian roulette clears the seat',lambda:me()['casinoTable']==-1)
finally:report('card-session015-modes',checks,fixtures=['Admin chips and approach positioning; all chairs, choices and hand actions use real input','Dealer-loss outcome fixture for Russian roulette'])
