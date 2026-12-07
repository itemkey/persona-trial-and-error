"""World cashier, all five station routes, card view and seat input regression.

Currency, participant placement, and optional deterministic outcomes are fixtures.
"""
import argparse,math,shutil
from phase4_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tab(i):return next(t for t in state()['tables'] if t['index']==i)
def cash(d):return sum(s['quantity'] for s in me()['slots'] if s['definition']==d)
def key(k,held):send(op='key',key=k,held=held,ui=True);time.sleep(.12)
def click(op,value=None):
    wait(lambda:any(b['action']==op and (value is None or b['value']==value) for b in state().get('casinoButtons',[])),6)
    b=next(b for b in state()['casinoButtons'] if b['action']==op and (value is None or b['value']==value))
    for action,held in [('move',False),('down',True),('up',False)]:send(op='pointer',action=action,x=b['x'],y=b['y'],held=held);time.sleep(.12)
    time.sleep(.25)
def aim(at):
    c=vec(me()['camera']);d=[at[i]-c[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def shot(n):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=src.stat().st_mtime_ns if src.exists() else 0;send(op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,15);shutil.copy2(src,ROOT/('Artifacts/Casino014/'+os.environ.get('PERSONA_REPORT_PREFIX','')+n+'.png'))
try:
    check('Peers connected',lambda:peers_ready(args.players),45)
    for r in range(args.players):
        if me(r).get('casinoTable',-1)>=0:send(r,op='table',table=me(r)['casinoTable'],move='leave')
    check('All seats detached before world checks',lambda:all(me(r).get('casinoTable')==-1 for r in range(args.players)))
    send(op='clear_inventory');time.sleep(.25);send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_Banknote.DA_Banknote',value=999);time.sleep(.4)
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_Banknote');send(op='slot',value=slot);time.sleep(.2);identity=held()['itemId'];send(op='drop')
    check('Dropping 999 bills preserves a single stack and identity',lambda:cash('DA_Banknote')==0 and len([i for i in state()['props'] if i['itemId']==identity and i['quantity']==999])==1)
    send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_Banknote.DA_Banknote',value=300);time.sleep(.4)
    place(0,-400,-437.5,-12505,yaw=180);time.sleep(.5);aim([-558,-437.5,-12488]);send(op='interact');time.sleep(.4);shot('cashier-world')
    send(op='ui_click',text='Купить 100 фишек');check('Existing booth cashier exchanges 100 bills one-to-one',lambda:cash('DA_CasinoChip')==100 and cash('DA_Banknote')==200)
    key('Escape',True);key('Escape',False)
    # Real movement along a continuous route, not only floor probes at endpoints.
    place(0,0,-950,-12505,yaw=-90);time.sleep(.4);send(op='move',x=1,y=0);samples=[]
    for _ in range(24):samples.append(vec(me()['position']));time.sleep(.08)
    send(op='move',x=0,y=0)
    check('Central aisle can be walked without floor loss',lambda:min(v[2] for v in samples)>-12530 and samples[-1][1]<samples[0][1]-300)
    shot('continuous-floor-walk')
    for index in [0,4,1,2,3]:
        for seat,(dx,dy) in enumerate([(-110,127),(110,127),(-200,-20),(200,-20)]):
            pos=vec(tab(index)['position']);place(0,pos[0]+dx,pos[1]+dy,pos[2]+95);time.sleep(.25);send(op='table',table=index,move='sit',value=seat)
            check('Table %d seat %d opens usable controls'%(index,seat),lambda:me().get('casinoTable')==index and 'tableUI' in state())
            if seat%2:click('leave')
            else:key('E',True);key('E',False)
            check('Table %d seat %d has a clear exit'%(index,seat),lambda:me().get('casinoTable')==-1 and -12530<vec(me()['position'])[2]<-12490)
    # Each non-poker station has only its own game and contextual actions.
    for index,expected in [(4,'blackjack'),(1,'dice'),(2,'roulette'),(3,'russian')]:
        pos=vec(tab(index)['position']);place(0,pos[0]-110,pos[1]+127,pos[2]+95);time.sleep(.25);send(op='table',table=index,move='sit',value=0)
        check('Dedicated %s table cannot choose another game'%expected,lambda:tab(index)['game']==expected and not any(b['action']=='choose' for b in state().get('casinoButtons',[])))
        click('leave');wait(lambda:me().get('casinoTable')==-1)
    send(op='save');check('World and inventory save cleanly',lambda:not state()['saveError'])
finally:report('casino014-world-%dp'%args.players,checks,fixtures=['Admin-issued bills','Diagnostic participant positions','Normal E interaction, rendered buttons and movement'])
