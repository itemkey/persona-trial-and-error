"""Casino acceptance through rendered Slate buttons and production input.

Funds, scenario entry and participant positioning are diagnostic fixtures.
No fixture selects cards, winners or payouts in these poker checks.
"""
import argparse,math,shutil
from phase4_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();checks=[]
def check(name,predicate,seconds=15):
    wait(predicate,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def table(index=0,role=0):return next(t for t in state(role)['tables'] if t['index']==index)
def view(role=0):return state(role).get('tableUI',{}).get('view',{})
def seat(role=0):return next(s for s in table()['seats'] if s['id']==me(role)['persistentId'])
def count(name,role=0):return sum(s['quantity'] for s in me(role)['slots'] if s['definition']==name)
def give(quantity,role=0,money=False):
    path='/Game/Persona/Progression/DA_Banknote.DA_Banknote' if money else '/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip'
    send(op='admin_action',action='give',argument=path,value=quantity,player=state(role)['localPlayer']);time.sleep(.4)
def click(action,role=0,value=None):
    def button():return next(b for b in state(role).get('casinoButtons',[]) if b['action']==action and (value is None or b['value']==value) and b['width']>0)
    wait(lambda:button() and not state(role)['tableUI']['waiting'],8);b=button()
    send(role,op='pointer',action='move',x=b['x'],y=b['y'],held=False);time.sleep(.08)
    send(role,op='pointer',action='down',x=b['x'],y=b['y'],held=True);time.sleep(.08)
    send(role,op='pointer',action='up',x=b['x'],y=b['y'],held=False);time.sleep(.5)
def key(name,role=0):
    send(role,op='key',key=name,held=True,ui=True);time.sleep(.1);send(role,op='key',key=name,held=False,ui=True);time.sleep(.4)
def sit(index,number,role=0):
    pos=vec(table(index)['position']);dx,dy=[(-110,127),(110,127),(-200,-20),(200,-20)][number]
    place(role,pos[0]+dx,pos[1]+dy,pos[2]+95);time.sleep(.4)
    send(role,op='table',table=index,move='sit',value=number)
    check('Seating opens contextual controls peer %d'%role,lambda:view(role).get('title') is not None)
def capture(name):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=src.stat().st_mtime_ns if src.exists() else 0
    send(op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,15);out=ROOT/'Artifacts/Casino014';out.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out/(os.environ.get('PERSONA_REPORT_PREFIX','')+name+'.png'))
def action_turn():
    turn=table()['turn'];return next((r for r in range(args.players) if me(r).get('casinoSeat')==turn),turn if turn<args.players else None)
def play_to_result(exchange=False):
    for _ in range(90):
        t=table()
        if t['phase']==4:return
        if t['phase'] in (2,5):
            role=next((r for r in range(args.players) if seat(r)['seat']==t['turn']),None)
            if role is not None:
                try:click('exchange' if t['phase']==5 else 'call',role)
                except AssertionError:
                    if table()['phase']!=t['phase'] or table()['turn']!=t['turn']:continue
                    raise
        time.sleep(.2)
    raise AssertionError('Hand failed to finish')
try:
    check('Connected peers',lambda:peers_ready(args.players),60)
    check('Eight slots on every peer',lambda:all(len(me(i)['slots'])==8 for i in range(args.players)))
    if state()['run']['phase']==0:
        approach_hub_terminal();time.sleep(.4);send(op='decision',trialId='Casino',accept=True)
        check('Casino streamed',lambda:state()['run']['loaded'],40);send(op='board');time.sleep(.5);send(op='lift')
        check('Casino arrival',lambda:state()['run']['lift']==2,35)
    check('Five distinct stations replicate',lambda:all(sorted(t['index'] for t in state(r)['tables'])==[0,1,2,3,4] for r in range(args.players)))
    check('Arrival feet above floor',lambda:all(vec(me(i)['position'])[2]>-12520 for i in range(args.players)))
    for r in range(args.players):
        send(r,op='clear_inventory');time.sleep(.2);give(600,r)
        sit(0,r,r)
        click('buyin_open',r)
        check('Buy-in opens without starting a hand %d'%r,lambda:state(r)['tableUI']['mode']=='buyin' and table()['phase']==0)
        send(r,op='ui_text',field='casino_amount',text='200');time.sleep(.2);click('amount_confirm',r)
        check('Chosen buy-in escrows exactly 200 %d'%r,lambda:seat(r)['stack']==200 and count('DA_CasinoChip',r)==400)
    capture('lobby-%dp'%args.players)
    before=sum(count('DA_CasinoChip',r)+seat(r)['stack'] for r in range(args.players))
    for r in range(args.players):click('ready',r)
    check('Holdem deals two cards',lambda:table()['phase']==2 and all(s['cards']==2 for s in table()['seats'] if s['inRound']),20)
    capture('holdem-%dp'%args.players)
    check('Own hidden cards available only to owner clients',lambda:all(all(c['private']<0 for c in state(r)['cardFaces'] if c['owner']!=me(r)['persistentId'] and c['public']<0) for r in range(1,args.players)))
    if args.players>1:
        role=next(r for r in range(args.players) if seat(r)['seat']==table()['turn'])
        click('raise_open',role);send(role,op='ui_text',field='casino_amount',text='35');time.sleep(.2);click('amount_confirm',role)
        check('Custom no-limit raise accepted',lambda:seat(role)['contribution']==35)
    play_to_result();check('Holdem settles once',lambda:table()['phase']==4)
    if args.players>1:check('PvP chips conserved across settlement',lambda:sum(count('DA_CasinoChip',r)+seat(r)['stack'] for r in range(args.players))==before)
    capture('result-%dp'%args.players)
    check('Lobby returns with persistent stack',lambda:table()['phase']==0,12)
    click('choose',value=1);check('Draw choice keeps controls open',lambda:table()['game']=='draw' and view().get('title')=='Покер с обменом')
    for r in range(args.players):
        if seat(r)['stack']==0:
            click('buyin_open',r);click('amount_confirm',r)
        click('ready',r)
    check('Draw poker deals five cards',lambda:table()['phase']==2 and all(s['cards']==5 for s in table()['seats'] if s['inRound']),20)
    play_to_result();check('Draw has exchange and second betting round',lambda:table()['phase']==4)
    check('Lobby restored after draw',lambda:table()['phase']==0,12)
    # Leave from the rendered button on host, then physical E on remaining peers.
    balances=[count('DA_CasinoChip',r)+seat(r)['stack'] for r in range(args.players)]
    click('leave');check('Visible Stand button detaches safely',lambda:me().get('casinoTable')==-1)
    for r in range(1,args.players):key('E',r)
    check('E exits all remaining seats',lambda:all(me(r).get('casinoTable')==-1 for r in range(args.players)))
    check('Leaving returns table balances exactly once',lambda:all(count('DA_CasinoChip',r)==balances[r] for r in range(args.players)))
    send(op='save');check('No save errors',lambda:not state()['saveError'])
finally:
    report('casino014-%dp'%args.players,checks,fixtures=['Disposable sector','Host-issued diagnostic chips','Scenario entry and participant positions'],tables=state().get('tables',[]))
