"""Physical-pointer helpers; fixtures remain in the calling acceptance scripts."""
import math,shutil
from phase4_checks import *

def visible_target(find):
    """Aim after the seat camera/deal settles, without retrying a mouse press.

    A snapshot taken during camera interpolation is not a stationary screen target.
    Keep the real pointer hit and server transaction assertions in the callers.
    """
    previous=None;stable=0;end=time.monotonic()+8
    while time.monotonic()<end:
        try:
            at=find()
            if previous and at['actor']==previous['actor'] and math.hypot(at['x']-previous['x'],at['y']-previous['y'])<.4:stable+=1
            else:stable=0
            if stable>=3:return at
            previous=at
        except (KeyError,StopIteration):previous=None;stable=0
        time.sleep(.15)
    raise AssertionError('Visible table target did not settle')
def tab(index=0,role=0):return next(t for t in state(role)['tables'] if t['index']==index)
def participant(r=0,index=0):return next(p for p in tab(index)['seats'] if p['id']==me(r)['persistentId'])
def coins(r=0):return sum(i['quantity'] for i in me(r)['slots'] if i['definition']=='DA_CasinoChip')
def obj(kind,r=0,index=0,value=None):return visible_target(lambda:next(o for o in state(r)['tableObjects'] if o['role']==kind and o['table']==index and o['seat'] in [-1,me(r)['casinoSeat']] and (value is None or o['value']==value)))
def point(name,r=0,index=0):return next(o for o in state(r)['tableTargets'] if o['name']==name and o['table']==index and o['seat']==me(r)['casinoSeat'])
def mouse(at,action,held=False,r=0,**kw):send(r,op='pointer',x=at['x'],y=at['y'],action=action,held=held,**kw);time.sleep(.14)
def click(kind,r=0,index=0):
    at=obj(kind,r,index);mouse(at,'move',r=r);mouse(at,'down',True,r);mouse(at,'up',r=r);time.sleep(.4)
def drag(kind,destination,r=0,index=0,amount=None,value=None):
    at=obj(kind,r,index,value);mouse(at,'move',r=r);mouse(at,'down',True,r);time.sleep(.25)
    if amount is not None:
        current=100 if kind=='Pocket' and index==0 else max(1,state(r)['tableUI']['view']['call'] or 10)
        if amount!=current:mouse(at,'wheel',True,r,wheel=(amount-current)/10)
    to=point(destination,r,index) if isinstance(destination,str) else destination
    mouse(to,'move',True,r);time.sleep(.25);mouse(to,'up',r=r);time.sleep(.6)
def tap(k,r=0):send(r,op='key',key=k,held=True,ui=True);time.sleep(.12);send(r,op='key',key=k,held=False,ui=True);time.sleep(.4)
def sit(r=0,index=0,seat=None):
    seat=r if seat is None else seat;p=vec(tab(index)['position']);dx,dy=[(-110,127),(110,127),(-200,-20),(200,-20)][seat];place(r,p[0]+dx,p[1]+dy,p[2]+95);time.sleep(.35);send(r,op='table',table=index,move='sit',value=seat);wait(lambda:me(r)['casinoTable']==index and 'tableUI' in state(r),10);time.sleep(.35)
def give(amount,r=0):send(op='admin_action',action='give',argument='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=amount,player=state(r)['localPlayer']);time.sleep(.4)
def shot(name):
    p=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime_ns if p.exists() else 0;send(op='shot');wait(lambda:p.exists() and p.stat().st_mtime_ns>stamp,15);out=ROOT/'Artifacts/Casino014';out.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out/(os.environ.get('PERSONA_REPORT_PREFIX','')+name+'.png'))
def finish(players):
    for _ in range(90):
        t=tab()
        if t['phase']==4:return
        if t['phase'] in [2,5]:
            r=next((r for r in players if participant(r)['seat']==t['turn']),None)
            if r is not None:
                if t['phase']==5:click('Deck',r)
                elif state(r)['tableUI']['view']['call']:drag('Bankroll','wager',r)
                else:
                    at=point('wager',r);mouse(at,'move',r=r);mouse(at,'down',True,r);mouse(at,'up',r=r);time.sleep(.35)
        time.sleep(.15)
    raise AssertionError('Physical hand did not settle')
