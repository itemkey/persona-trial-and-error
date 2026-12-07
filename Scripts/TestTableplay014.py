"""World interaction acceptance. Real Slate pointer drags, never button delegates.

Test currency, location entry and participant positions are explicit fixtures.
Card faces, hand results and payouts use the production server.
"""
import argparse,shutil,math
from phase4_checks import *
from tableplay014_checks import visible_target
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);p.add_argument('--cashier',action='store_true');args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def table(index=0):return next(t for t in state()['tables'] if t['index']==index)
def part(r):return next(p for p in table()['seats'] if p['id']==me(r)['persistentId'])
def currency(name,r=0):return sum(i['quantity'] for i in me(r)['slots'] if i['definition']==name)
def piece(kind,r=0,index=0,value=None):
    def find():return next(o for o in state(r)['tableObjects'] if o['role']==kind and o['table']==index and (o['seat'] in [-1,me(r)['casinoSeat']] or index==-1) and (value is None or o['value']==value) and 'x' in o)
    return visible_target(find)
def target(name,r=0,index=0):return next(o for o in state(r)['tableTargets'] if o['name']==name and o['table']==index and (o['seat']==me(r)['casinoSeat'] or index==-1))
def pointer(at,action,held=False,r=0,**kw):send(r,op='pointer',x=at['x'],y=at['y'],action=action,held=held,**kw);time.sleep(.12)
def click(kind,r=0,index=0):
    obj=piece(kind,r,index);pointer(obj,'move',r=r);pointer(obj,'down',True,r);pointer(obj,'up',r=r);time.sleep(.4)
def drag(kind,destination,r=0,index=0,amount=None,capture=None,value=None):
    obj=piece(kind,r,index,value);pointer(obj,'move',r=r);pointer(obj,'down',True,r);time.sleep(.35)
    if amount is not None:
        ui=state(r).get('cashierUI') if index==-1 else state(r)['tableUI'];current=ui.get('amount',10)
        # Whole-tens test sums use the real wheel; no amount field is set directly.
        delta=(amount-current)/10
        if delta:pointer(obj,'wheel',True,r,wheel=delta)
    if capture:shot(capture)
    at=target(destination,r,index);pointer(at,'move',True,r);time.sleep(.3);pointer(at,'up',r=r);time.sleep(.6)
def tap(k,r=0):send(r,op='key',key=k,held=True,ui=True);time.sleep(.12);send(r,op='key',key=k,held=False,ui=True);time.sleep(.4)
def shot(n):
    source=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=source.stat().st_mtime_ns if source.exists() else 0;send(op='shot');wait(lambda:source.exists() and source.stat().st_mtime_ns>stamp,15);out=ROOT/'Artifacts/Casino014';out.mkdir(parents=True,exist_ok=True);shutil.copy2(source,out/(os.environ.get('PERSONA_REPORT_PREFIX','')+n+'.png'))
def sit(r,index=0,seat=None):
    seat=r if seat is None else seat;at=vec(table(index)['position']);dx,dy=[(-110,127),(110,127),(-200,-20),(200,-20)][seat];place(r,at[0]+dx,at[1]+dy,at[2]+95);time.sleep(.3);send(r,op='table',table=index,move='sit',value=seat)
    check('Physical seat %d peer %d'%(seat,r),lambda:me(r)['casinoTable']==index and 'tableUI' in state(r))
def play():
    seen_exchange=False
    for _ in range(90):
        t=table()
        if t['phase']==4:return seen_exchange
        if t['phase'] in [2,5]:
            role=next((r for r in range(args.players) if part(r)['seat']==t['turn']),None)
            if role is not None:
                if t['phase']==5:
                    before=next(c['private'] for c in state(role)['cardFaces'] if c['owner']==me(role)['persistentId'] and c['index']==0 and c['table']==0)
                    drag('Card','muck',role,value=0);click('Deck',role);seen_exchange=True
                    check('Dealer replaces the surrendered card peer %d'%role,lambda:next(c['private'] for c in state(role)['cardFaces'] if c['owner']==me(role)['persistentId'] and c['index']==0 and c['table']==0)!=before)
                elif state(role)['tableUI']['view']['call']>0:drag('Bankroll','wager',role)
                else:
                    at=target('wager',role);pointer(at,'move',r=role);pointer(at,'down',True,role);pointer(at,'up',r=role);time.sleep(.4)
        time.sleep(.15)
    raise AssertionError('Physical hand did not complete')
try:
    check('Connected requested peers',lambda:peers_ready(args.players),60)
    if state()['run']['phase']==0:
        approach_hub_terminal();time.sleep(.3);send(op='decision',trialId='Casino',accept=True);check('Casino streamed',lambda:state()['run']['loaded'],40);send(op='board');time.sleep(.4);send(op='lift');check('Casino landing',lambda:state()['run']['lift']==2,35)
    check('Five physical stations present',lambda:len(state()['tables'])==5)
    if args.cashier:
        send(op='clear_inventory');time.sleep(.3);send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_Banknote.DA_Banknote',value=300);time.sleep(.4)
        place(0,-420,-437.5,-12505,yaw=180);time.sleep(.5);eye=vec(me()['camera']);d=[-558-eye[0],-437.5-eye[1],-12488-eye[2]];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.2);send(op='interact')
        check('Cashier opens counter without a menu',lambda:'cashierUI' in state());shot('cashier-counter')
        drag('CashBills','cashier',index=-1,amount=100)
        check('Physical bills exchange once at one-to-one rate',lambda:currency('DA_Banknote')==200 and currency('DA_CasinoChip')==100)
        drag('CashChips','cashier',index=-1,amount=100)
        check('Physical chip redemption returns bills',lambda:currency('DA_Banknote')==300 and currency('DA_CasinoChip')==0)
        tap('E');check('E leaves cashier control',lambda:'cashierUI' not in state())
    for r in range(args.players):
        send(r,op='clear_inventory');time.sleep(.2);send(op='admin_action',action='give',argument='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=600,player=state(r)['localPlayer']);time.sleep(.3);sit(r)
        check('No text action buttons behind table controls',lambda:len(state(r).get('casinoButtons',[]))==0)
        drag('Pocket','rack',r)
        check('Mouse transfer deposits exactly 100',lambda:part(r)['stack']==100 and currency('DA_CasinoChip',r)==500)
    shot('table-no-panel-%dp'%args.players)
    initial=sum(currency('DA_CasinoChip',r)+part(r)['stack'] for r in range(args.players))
    click('ModeHoldem');check('Physical mode card selects holdem',lambda:table()['game']=='holdem')
    for r in range(args.players):click('Deck',r)
    check('Deck interaction starts two-card holdem',lambda:table()['phase']==2 and all(p['cards']==2 for p in table()['seats'] if p['inRound']),20)
    # Inspect one actual card, then release it over its original place.
    wait(lambda:not state()['tableUI']['waiting'] and state()['tableUI']['view']['hand']==table()['round'] and state()['tableUI']['view']['phase']==2);obj=piece('Card');pointer(obj,'move');pointer(obj,'down',True);check('A card is actually held for inspection',lambda:state()['tableUI']['inspect'],4);time.sleep(.6);shot('card-in-hand-%dp'%args.players);pointer(obj,'move',True);pointer(obj,'up');time.sleep(.5)
    check('Looking at a card does not spend chips',lambda:currency('DA_CasinoChip')==500)
    if args.players>1:
        check('Other clients never receive private faces',lambda:all(all(c['private']<0 for c in state(r)['cardFaces'] if c['owner']!=me(r)['persistentId'] and c['public']<0) for r in range(1,args.players)))
    play();check('Physical holdem settles',lambda:table()['phase']==4)
    if args.players>1:check('Human chip conservation after holdem',lambda:sum(currency('DA_CasinoChip',r)+part(r)['stack'] for r in range(args.players))==initial)
    shot('physical-result-%dp'%args.players);check('Persistent-stack lobby returns',lambda:table()['phase']==0,12)
    click('ModeDraw');check('Mode card changes to draw poker',lambda:table()['game']=='draw')
    for r in range(args.players):
        if not part(r)['stack']:drag('Pocket','rack',r)
        click('Deck',r)
    check('Draw poker deals five real cards',lambda:table()['phase']==2 and all(p['cards']==5 for p in table()['seats'] if p['inRound']),20)
    exchanged=play();check('Draw includes exchange and second betting round',lambda:exchanged and table()['phase']==4)
    check('Draw returns to persistent lobby',lambda:table()['phase']==0,12)
    totals=[currency('DA_CasinoChip',r)+part(r)['stack'] for r in range(args.players)]
    for r in range(args.players):tap('E',r)
    check('E exits all physical seats safely',lambda:all(me(r)['casinoTable']==-1 and vec(me(r)['position'])[2]>-12530 for r in range(args.players)))
    check('Unspent stacks returned exactly once',lambda:all(currency('DA_CasinoChip',r)==totals[r] for r in range(args.players)))
finally:report('tableplay014-%dp'%args.players,checks,fixtures=['Host-issued test currency','Scenario entry','Diagnostic participant positions'],tables=state().get('tables',[]))
