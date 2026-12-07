"""Save/reconnect exact hand, late spectator, replay and pending payout checks."""
import sys,math
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tab(role=0):return next(t for t in state(role)['tables'] if t['index']==0)
def action(move,value=0,role=0,**kw):
    if role and 'revision' not in kw:
        revision=tab()['revision'];wait(lambda:tab(role)['revision']==revision,5)
    send(role,op='table',table=0,move=move,value=value,**kw);time.sleep(.85)
def chips(role=0):return sum(s['quantity'] for s in me(role)['slots'] if s['definition']=='DA_CasinoChip')
def sit(role,seat):
    pos=vec(tab()['position']);offset=[[-110,127], [110,127],[-200,-20],[200,-20]][seat];place(role,pos[0]+offset[0],pos[1]+offset[1],pos[2]+95);time.sleep(.3);action('sit',seat,role);check('Seat peer '+str(role),lambda:any(p['seat']==seat and p['id']==me(role)['persistentId'] for p in tab()['seats']))
def private():return sorted((c['owner'],c['private']) for c in state()['cardFaces'] if c['table']==0)
try:
    count=len([c for c in state()['characters'] if not c['npc'] and not c['offline']]);check('At least two connected peers',lambda:peers_ready(count) and count>=2)
    if state()['run']['phase']==0:
        approach_hub_terminal();time.sleep(.3);send(op='decision',trialId='Casino',accept=True);wait(lambda:state()['run']['loaded'],35);send(op='board');time.sleep(.4);send(op='lift');check('Casino reached',lambda:state()['run']['lift']==2,35)
    for role in range(count):
        if me(role).get('casinoTable',-1)>=0:send(role,op='table',table=me(role)['casinoTable'],move='leave',value=0)
    time.sleep(.5);check('Card table lobby',lambda:tab()['phase']==0,35)
    for role in [0,1]:
        send(op='admin_action',action='give',argument='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=200,player=state(role)['localPlayer']);time.sleep(.3);sit(role,role)
    action('choose',0);action('ready');action('ready',role=1);check('Same ready players dealt a hand',lambda:tab()['phase']==2,18)
    if count>2:
        sit(2,2);action('ready',role=2);check('Late seat remains spectator',lambda:not next(p for p in tab()['seats'] if p['seat']==2)['inRound'])
    check('Peer has own cards but no opponents secrets',lambda:len(state(1)['cardFaces'])>=10 and all(c['private']<0 for c in state(1)['cardFaces'] if c['owner']!=me(1)['persistentId'] and c['public']<0))
    identity=tab()['round'];cards=private();balances=[chips(i) for i in [0,1]];revision=tab()['revision'];slot=state()['sector'];old=state()['localPlayer']
    send(op='save');time.sleep(.3);send(op='load_sector',slot=slot)
    check('Host restored the same hand',lambda:state()['localPlayer']!=old and bool(me()) and len(state()['tables'])==4 and tab()['round']==identity and tab()['phase']==2,40)
    reconnect_peers(count)
    check('Exact closed cards retained across load',lambda:private()==cards)
    check('Escrow is not charged a second time',lambda:[chips(i) for i in [0,1]]==balances)
    check('Seats restored after reconnect',lambda:all(me(i).get('casinoTable')==0 for i in [0,1]))
    check('Reconnected peer still sees only own hand',lambda:all(c['private']<0 for c in state(1)['cardFaces'] if c['owner']!=me(1)['persistentId'] and c['public']<0))
    for _ in range(2):action('exchange',role=tab()['turn'])
    check('Restored hand settles once',lambda:tab()['phase']==4)
    paid=[chips(i) for i in [0,1]];action('exchange',role=0,revision=revision)
    check('Replayed pre-load action cannot repeat payout',lambda:[chips(i) for i in [0,1]]==paid)
    check('Return to table lobby',lambda:tab()['phase']==0,12)
    # Force a known win only for the pending-payout/full-inventory scenario.
    for role in range(1,count):
        if me(role).get('casinoTable')==0:action('leave',role=role)
    action('choose',2);action('ready');check('Solo blackjack entered',lambda:tab()['phase']==1,18)
    action('fixture',deck=[12,11,8,7]+list(range(0,7))+list(range(13,52)))
    check('Blackjack cards dealt',lambda:tab()['phase']==2,12)
    # Six separate guns occupy free slots; one chip stack is deliberately full.
    need=999-chips();
    if need>0:send(op='admin_action',action='give',argument='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=need);time.sleep(.4)
    send(op='admin_action',action='give',argument='/Game/Persona/Items/DA_Shotgun.DA_Shotgun',value=8);time.sleep(.6)
    check('Inventory full before payout',lambda:all(s['definition']!='None' for s in me()['slots']))
    action('stand');check('Winnings wait at table without destruction',lambda:tab()['phase']==4 and any(p['pending']>0 for p in tab()['seats'] if p['seat']==0))
    send(op='slot',value=7);time.sleep(.2);send(op='drop');time.sleep(.3);action('claim');check('Pending winnings can be claimed after freeing space',lambda:all(p['pending']==0 for p in tab()['seats'] if p['seat']==0))
    action('leave');send(op='save');check('No save errors',lambda:not state()['saveError'])
finally:report('casino013-resume',checks,fixtures=['Host-issued test chips and guns','Participant placement','Fixed blackjack deck for full-inventory payout only'])
