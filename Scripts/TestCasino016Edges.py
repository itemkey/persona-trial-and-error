"""Late spectators, input modes, active exit and same-hand reload with real UI."""
import argparse
from session016_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=2);args=p.parse_args();checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def participant(r):return next(p for p in tab()['seats'] if p['id']==me(r)['persistentId'])
def faces():return sorted((c['owner'],c['index'],c['private']) for c in state()['cardFaces'] if c['table']==0)
try:
    check('All peers connected',lambda:args.players>=2 and peers_ready(args.players),60);enter(args.players)
    for r in range(args.players):
        send(r,op='clear_inventory');time.sleep(.2);give(400,r)
    sit(0)
    if tab()['phase']==4:click('again')
    sit(1);click('choose');click('select_mode',value=0)
    for r in [0,1]:click('start',r)
    check('Two participants start a hand',lambda:tab()['phase']==2,25)
    # The third and fourth clients arrive after dealing; no payment or action.
    for r in range(2,args.players):
        sit(r);check('Late peer %d observes without being charged'%r,lambda:not view(r)['participating'] and coins(r)==400)
        click('queue',r);check('Late peer %d can request the next hand'%r,lambda:view(r)['queued'])
        turn=tab()['turn'];click('leave',r);check('Observer leaving preserves the current turn '+str(r),lambda:me(r)['casinoTable']==-1 and tab()['turn']==turn)
    before=me()['view'];at=dict(x=900,y=400);mouse(at,'move');send(op='key',key='LeftShift',held=True,ui=True);check('Shift enters look mode',lambda:state()['tableUI']['look']);mouse(dict(x=960,y=430),'move');check('Look moves the head without a game action',lambda:me()['view']!=before);mouse(at,'move');send(op='key',key='LeftShift',held=False,ui=True);check('Releasing Shift restores interaction',lambda:not state()['tableUI']['look'])
    key('Tab');check('Inventory stays closed at the table',lambda:me()['casinoTable']==0 and not state()['panelOpen'])
    touch(owncard());check('Cards inspect before Escape',lambda:state()['tableUI']['inspect']);key('Escape');check('Escape returns the cards before pausing',lambda:not state()['tableUI']['inspect'] and not state()['pauseOpen'])
    key('Escape');check('Escape opens pause without leaving the seat',lambda:state()['pauseOpen'] and me()['casinoTable']==0);key('Escape');check('Closing pause restores the same table controls',lambda:not state()['pauseOpen'] and me()['casinoTable']==0 and bool(state()['casinoButtons']))
    click('leave');check('Active exit asks for a brief confirmation',lambda:state()['tableUI']['dialog']=='leave');key('Escape');check('Cancelling exit keeps the live hand',lambda:state()['tableUI']['dialog']=='' and me()['casinoTable']==0)
    identity=tab()['round'];secret=faces();inventory=[coins(r) for r in [0,1]];balances=[participant(r)['stack'] for r in [0,1]];slot=state()['sector'];old=state()['localPlayer']
    send(op='save');time.sleep(.5);send(op='load_sector',slot=slot)
    check('Same hand restored',lambda:state()['localPlayer']!=old and bool(me()) and len(state()['tables'])==5 and tab()['round']==identity and tab()['phase']==2,60);reconnect_peers(args.players)
    check('Both seats and controls restored',lambda:all(me(r)['casinoTable']==0 and 'tableUI' in state(r) for r in [0,1]),20)
    check('Private cards unchanged after load',lambda:faces()==secret)
    check('No repeated buy-in on load',lambda:[coins(r) for r in [0,1]]==inventory and [participant(r)['stack'] for r in [0,1]]==balances)
    check('Guest receives no opponents private faces',lambda:all(c['private']<0 for c in state(1)['cardFaces'] if c['owner']!=me(1)['persistentId'] and c['public']<0))
    acting=next(r for r in [0,1] if view(r)['turn']);amount=view(acting)['min'];click('raise',acting);check('Raise button visibly commits the entered total',lambda:participant(acting)['contribution']==amount,10)
    finish([0,1]);check('Restored hand settles once',lambda:tab()['phase']==4)
    for r in [0,1]:click('leave',r)
    check('All controls released after exit',lambda:all(me(r)['casinoTable']==-1 for r in [0,1]))
finally:report('casino016-edges-%dp'%args.players,checks,fixtures=['Admin chips and approach positioning','Saving/loading the test sector; card and action input uses actual widgets'])
