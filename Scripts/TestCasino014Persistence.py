"""Persist a real no-limit hand, reconnect and settle without a second debit.

Test chips, participant placement and host reset are explicit fixtures.
"""
import argparse
from phase4_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=2);args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tab(r=0):return next(t for t in state(r)['tables'] if t['index']==0)
def player(r):return next(p for p in tab()['seats'] if p['id']==me(r)['persistentId'])
def chips(r):return sum(i['quantity'] for i in me(r)['slots'] if i['definition']=='DA_CasinoChip')
def cards():return sorted((c['owner'],c['index'],c['private']) for c in state()['cardFaces'] if c['table']==0)
def click(op,r=0,value=None):
    wait(lambda:any(b['action']==op and (value is None or b['value']==value) for b in state(r).get('casinoButtons',[])),8)
    b=next(b for b in state(r)['casinoButtons'] if b['action']==op and (value is None or b['value']==value))
    for action,held in [('move',False),('down',True),('up',False)]:send(r,op='pointer',action=action,x=b['x'],y=b['y'],held=held);time.sleep(.12)
    time.sleep(.25)
def sit(r):
    at=vec(tab()['position']);place(r,at[0]+(-110 if r==0 else 110),at[1]+127,at[2]+95);time.sleep(.3);send(r,op='table',table=0,move='sit',value=r);wait(lambda:me(r).get('casinoTable')==0 and 'tableUI' in state(r))
def finish():
    for _ in range(32):
        if tab()['phase']==4:return
        if tab()['phase']==2:click('call',next(r for r in [0,1] if player(r)['seat']==tab()['turn']))
        else:time.sleep(.2)
    raise AssertionError('Hand did not settle')
try:
    check('At least two connected peers',lambda:args.players>=2 and peers_ready(args.players),45)
    for r in range(args.players):
        if me(r).get('casinoTable',-1)>=0:send(r,op='table',table=me(r)['casinoTable'],move='leave')
    time.sleep(.5);send(op='admin_action',action='casino_reset');time.sleep(.5)
    for r in [0,1]:
        send(op='admin_action',action='give',argument='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=400,player=state(r)['localPlayer']);time.sleep(.3);sit(r);click('choose',r,value=0);click('buyin_open',r);send(r,op='ui_text',field='casino_amount',text='200');time.sleep(.15);click('amount_confirm',r)
        check('Buy-in entered exactly once peer '+str(r),lambda:player(r)['stack']==200)
    total=sum(chips(r)+player(r)['stack'] for r in [0,1])
    for r in [0,1]:click('ready',r)
    check('Both peers enter a no-limit hand',lambda:tab()['phase']==2 and all(player(r)['cards']==2 for r in [0,1]),20)
    identity=tab()['round'];secret=cards();balances=[chips(r) for r in [0,1]];escrow=[player(r)['stack'] for r in [0,1]];revision=tab()['revision'];slot=state()['sector'];old=state()['localPlayer']
    send(op='save');time.sleep(.4);send(op='load_sector',slot=slot)
    check('Host restores the identical hand',lambda:state()['localPlayer']!=old and bool(me()) and len(state()['tables'])==5 and tab()['round']==identity and tab()['phase']==2,50)
    reconnect_peers(args.players)
    check('Both seated peers regain contextual UI',lambda:all(me(r).get('casinoTable')==0 and 'tableUI' in state(r) for r in [0,1]),20)
    check('Deck and closed cards were not rerolled',lambda:cards()==secret)
    check('Inventory and live stacks not debited again',lambda:[chips(r) for r in [0,1]]==balances and [player(r)['stack'] for r in [0,1]]==escrow)
    check('Reconnected client receives no opponent secrets',lambda:all(c['private']<0 for c in state(1)['cardFaces'] if c['owner']!=me(1)['persistentId'] and c['public']<0))
    finish();check('Restored hand settles once',lambda:tab()['phase']==4)
    check('Settlement conserves all human chips',lambda:sum(chips(r)+player(r)['stack'] for r in [0,1])==total)
    paid=[player(r)['stack'] for r in [0,1]]
    send(op='table',table=0,move='call',revision=revision);time.sleep(.4);check('A pre-load action cannot repeat settlement',lambda:[player(r)['stack'] for r in [0,1]]==paid)
    check('Next hand lobby preserves the same stacks',lambda:tab()['phase']==0 and [player(r)['stack'] for r in [0,1]]==paid,12)
    # Reset is a host diagnostic action; its refund must also be idempotent.
    send(op='admin_action',action='casino_reset');time.sleep(.5)
    check('Reset returns persistent stacks exactly once',lambda:sum(chips(r) for r in [0,1])==total and all(player(r)['stack']==0 for r in [0,1]))
    send(op='admin_action',action='casino_reset');time.sleep(.5)
    check('Repeated reset cannot duplicate refunded stacks',lambda:sum(chips(r) for r in [0,1])==total)
    for r in [0,1]:click('leave',r)
finally:report('casino014-persistence-%dp'%args.players,checks,fixtures=['Host-issued chips','Participant placement','Host table reset'],tables=state().get('tables',[]))
