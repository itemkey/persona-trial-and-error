"""Physical table/cashier network checks. Test funds and movement are explicit fixtures."""
import argparse,math,shutil
from phase4_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=2);args=p.parse_args();checks=[]
def check(name,predicate,seconds=15):
    wait(predicate,seconds);checks.append({'check':name,'passed':True});print('PASS',name,flush=True)
def table(index,role=0):return next(t for t in state(role)['tables'] if t['index']==index)
def move(index,action,value=0,role=0,**kw):
    if role and 'revision' not in kw:
        revision=table(index)['revision'];wait(lambda:table(index,role)['revision']==revision,5)
    send(role,op='table',table=index,move=action,value=value,**kw)
    # Allow a round-trip before choosing the next participant under packet lag.
    time.sleep(.85)
def count(name,role=0):return sum(s['quantity'] for s in me(role)['slots'] if s['definition']==name)
def give(name,quantity,role=0):
    path='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip' if name=='chips' else '/Game/Persona/Progression/DA_Banknote.DA_Banknote'
    send(op='admin_action',action='give',argument=path,value=quantity,player=state(role)['localPlayer']);time.sleep(.5)
def sit(index,seat,role=0):
    pos=vec(table(index)['position']);offset=[[-110,127,56],[110,127,56],[-200,-20,56],[200,-20,56]][seat]
    place(role,pos[0]+offset[0],pos[1]+offset[1],pos[2]+95);time.sleep(.4);move(index,'sit',seat,role)
    check('Seat %d table %d peer %d'%(seat,index,role),lambda:any(p['seat']==seat and p['id']==me(role)['persistentId'] for p in table(index)['seats']))
def aim(point,role=0):
    eye=vec(me(role)['camera']);d=[point[i]-eye[i] for i in range(3)];send(role,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.3)
def capture(name):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=src.stat().st_mtime_ns if src.exists() else 0;send(op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,10);shutil.copy2(src,ROOT/('Artifacts/Overhaul013/'+name+'.png'))
try:
    check('Connected peers',lambda:peers_ready(args.players),60)
    check('Eight inventory slots on every peer',lambda:all(len(me(i)['slots'])==8 for i in range(args.players)))
    if state()['run']['phase']==0:
        approach_hub_terminal();time.sleep(.4);send(op='decision',trialId='Casino',accept=True);check('Casino streamed',lambda:state()['run']['loaded'],35);send(op='board');time.sleep(.5);send(op='lift');check('Casino arrival',lambda:state()['run']['lift']==2,35)
    check('Exactly four replicated tables',lambda:all(len(state(i)['tables'])==4 for i in range(args.players)))
    check('Arrival feet remain above floor',lambda:all(vec(me(i)['position'])[2]>-12520 for i in range(args.players)))
    send(op='clear_inventory');time.sleep(.5);give('money',999)
    check('Exactly 999 bills issued',lambda:count('DA_Banknote')==999)
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_Banknote');send(op='slot',value=slot);time.sleep(.3);before=held()['itemId']
    send(op='drop');check('Drop preserves one 999 stack and identity',lambda:count('DA_Banknote')==0 and len([p for p in state()['props'] if p['definition']=='DA_Banknote' and p['itemId']==before and p['quantity']==999])==1)
    # Reset only diagnostic inventories; dropped stack is left as a visible test fixture.
    give('money',100);place(0,420,-490,-12505,yaw=0);time.sleep(.4);aim([580,-490,-12460]);send(op='interact');time.sleep(.5)
    send(op='ui_click',text='Купить 100 фишек');check('Cashier exchanges physical currency 1:1',lambda:count('DA_CasinoChip')==100 and count('DA_Banknote')==0)
    send(op='progression',action='casino',round='cashier',step=1,move='buy',value=100);time.sleep(.4);check('Replayed cashier revision does not pay twice',lambda:count('DA_CasinoChip')==100)
    send(op='key',key='Escape',held=True);send(op='key',key='Escape',held=False)
    for role in range(1,args.players):give('chips',300,role)
    give('chips',300)
    for role in range(args.players):sit(0,role,role)
    move(0,'choose',0)
    # Both requests use a revision sampled before either action is processed.
    rev=table(0)['revision']
    for role in range(args.players):send(role,op='table',table=0,move='ready',value=0,revision=rev)
    check('Simultaneous ready includes all participants',lambda:table(0)['phase']>0 and len([p for p in table(0)['seats'] if p['inRound']])==args.players,18)
    check('Draw poker dealt five cards',lambda:table(0)['phase']==2 and all(p['cards']==5 for p in table(0)['seats'] if p['inRound']),12)
    if args.players>1:check('Remote clients receive only their own hidden faces',lambda:all(all(c['private']<0 for c in state(r)['cardFaces'] if c['owner']!=me(r)['persistentId'] and c['public']<0) and all(c['private']>=0 for c in state(r)['cardFaces'] if c['owner']==me(r)['persistentId']) for r in range(1,args.players)))
    own=next(c for c in state()['cardFaces'] if c['owner']==me()['persistentId'] and c['index']==0);at=vec(own['position']);aim([at[0],at[1],at[2]+.3]);check('Own physical card can be targeted',lambda:me()['interactionActor']==own['actor']);send(op='interact');check('E marks a physical card for the exchange',lambda:vec(next(c for c in state()['cardFaces'] if c['owner']==me()['persistentId'] and c['index']==0)['position'])[2]>at[2]+2)
    aim([-330,-750,-12515]);capture('physical_draw')
    total_before=sum(count('DA_CasinoChip',r) for r in range(args.players))
    for _ in range(args.players):
        turn=table(0)['turn'];move(0,'exchange',role=turn)
    check('Poker settles once',lambda:table(0)['phase']==4)
    check('PvP pot conservation / solo fixed-stake payout',lambda:sum(count('DA_CasinoChip',r) for r in range(args.players))==total_before+10*args.players if args.players>1 else count('DA_CasinoChip')-total_before in (0,10,20))
    settled=sum(count('DA_CasinoChip',r) for r in range(args.players));move(0,'exchange');check('Extra action cannot repay pot',lambda:sum(count('DA_CasinoChip',r) for r in range(args.players))==settled)
    check('Poker lobby reopened',lambda:table(0)['phase']==0,12)
    move(0,'choose',1)
    for role in range(args.players):move(0,'ready',role=role)
    check('Holdem started',lambda:table(0)['phase']==2,15)
    for _ in range(32):
        t=table(0)
        if t['phase']!=2:break
        if t['turn']>=args.players:wait(lambda:table(0)['phase']!=2 or table(0)['turn']<args.players,5);continue
        move(0,'call',role=t['turn'])
    check('Holdem fixed-limit streets settle',lambda:table(0)['phase']==4,12)
    check('Holdem lobby reopened',lambda:table(0)['phase']==0,12)
    move(0,'choose',2)
    for role in range(args.players):move(0,'ready',role=role)
    check('Blackjack started',lambda:table(0)['phase']==2,15)
    for _ in range(args.players):move(0,'stand',role=table(0)['turn'])
    check('Blackjack settles against dealer',lambda:table(0)['phase']==4)
    check('Blackjack lobby reopened',lambda:table(0)['phase']==0,12)
    for role in range(args.players):move(0,'leave',role=role)
    sit(1,0);move(1,'ready');check('Dice common roll settles',lambda:table(1)['phase']==4,20)
    move(1,'leave');sit(2,0);move(2,'bet',37);move(2,'ready');check('Roulette completes physical spin',lambda:table(2)['phase']==4,22)
    move(2,'leave');sit(3,0);move(3,'ready');check('Russian duel starts',lambda:table(3)['phase']==2,18);move(3,'fixture',1,danger=True)
    move(3,'next');check('Dealer loss settles as player victory',lambda:table(3)['phase']==4 and table(3)['seats'][0]['outcome']==1,10)
    send(op='save');time.sleep(.7);check('Physical tables save without error',lambda:not state()['saveError'])
finally:report('casino013-%dp'%args.players,checks,fixtures=['Test bills/chips via host admin','Diagnostic participant placement','Russian dangerous turn fixture'],tables=state()['tables'])
