"""Real pointer/key acceptance helpers for the new session UI.

Currency, scenario entry and approach positions are declared fixtures by callers.
No button delegate or production-action RPC substitutes for a UI action here.
"""
import math,shutil
from phase4_checks import *
from tableplay014_checks import visible_target
def tab(index=0,r=0):return next(t for t in state(r)['tables'] if t['index']==index)
def view(r=0):return state(r)['tableUI']['view']
def coins(r=0,bills=False):return sum(i['quantity'] for i in me(r)['slots'] if i['definition']==('DA_Banknote' if bills else 'DA_CasinoChip'))
def mouse(at,action,held=False,r=0,**kw):send(r,op='pointer',x=at['x'],y=at['y'],action=action,held=held,**kw);time.sleep(.18)
def button(op,r=0,value=None,enabled=True):
    def find():return next(b for b in state(r)['casinoButtons'] if b['action']==op and (value is None or b['value']==value) and b['width']>0 and (not enabled or b['enabled']))
    previous=None;stable=0;end=time.monotonic()+12
    while time.monotonic()<end:
        try:
            at=find()
            if previous and math.hypot(at['x']-previous['x'],at['y']-previous['y'])<.4 and abs(at['width']-previous['width'])<.4:stable+=1
            else:stable=0
            if stable>=3:return at
            previous=at
        except (StopIteration,KeyError,ValueError):previous=None;stable=0
        time.sleep(.15)
    raise AssertionError('Visible button did not settle: '+op)
def click(op,r=0,value=None):
    b=button(op,r,value);mouse(b,'move',r=r);mouse(b,'down',True,r);mouse(b,'up',r=r);time.sleep(.35)
def key(k,r=0,ui=True):send(r,op='key',key=k,held=True,ui=ui);time.sleep(.12);send(r,op='key',key=k,held=False,ui=ui);time.sleep(.3)
def obj(kind,r=0,index=0,value=None):return visible_target(lambda:next(o for o in state(r)['tableObjects'] if o['role']==kind and o['table']==index and o['seat'] in [-1,me(r)['casinoSeat']] and (value is None or o['value']==value)))
def touch(at,r=0):mouse(at,'move',r=r);mouse(at,'down',True,r);mouse(at,'up',r=r);time.sleep(.35)
def look(point,r=0):
    eye=vec(me(r)['camera']);d=[point[i]-eye[i] for i in range(3)];send(r,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.4)
def sit(r=0,index=0,seat=None):
    seat=r if seat is None else seat;p=vec(tab(index)['position']);sx,sy=[(-110,127),(110,127),(-200,-20),(200,-20)][seat];dx,dy=[(0,75),(0,75),(-75,0),(75,0)][seat]
    approach=[p[0]+sx+dx,p[1]+sy+dy,p[2]+94];place(r,*approach)
    wait(lambda:math.dist(vec(me(r)['position']),approach)<3,15);time.sleep(1.0)
    wanted=next(o['actor'] for o in state(r)['tableObjects'] if o['role']=='Seat' and o['table']==index and o['seat']==seat)
    for _ in range(5):
        look([p[0]+sx,p[1]+sy,p[2]+75],r);time.sleep(.25)
        if me(r)['interactionActor']==wanted:break
    wait(lambda:me(r)['interactionActor']==wanted,6);key('E',r,ui=False)
    wait(lambda:me(r)['casinoTable']==index and 'tableUI' in state(r));time.sleep(.6)
def give(n,r=0,bills=False):send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_Banknote.DA_Banknote' if bills else '/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=n,player=state(r)['localPlayer']);time.sleep(.4)
def screenshot(name,r=0):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/('Artifacts/Previews/Player%d_game.png'%r);stamp=src.stat().st_mtime_ns if src.exists() else 0;send(r,op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,15);out=ROOT/'Artifacts/Casino015';out.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out/(os.environ.get('PERSONA_REPORT_PREFIX','')+name+'.png'))
def enter(count):
    if state()['run']['phase']!=0:return
    approach_hub_terminal();time.sleep(.4);send(op='decision',trialId='Casino',accept=True)
    wait(lambda:all(state(r)['run']['loaded'] and state(r)['run']['id']==state()['run']['id'] for r in range(count)),70);time.sleep(.6);send(op='board');time.sleep(.5)
    for _ in range(12):
        if state()['run']['lift']!=0:break
        send(op='lift');time.sleep(.7)
    wait(lambda:state()['run']['lift']==2,35)
def finish(players,index=0):
    for _ in range(160):
        if tab(index)['phase']==4:return
        for r in players:
            if me(r)['casinoTable']!=index:continue
            data=view(r)
            if state(r)['tableUI']['waiting'] or data['stage'] in ['Executing','Dealing','Revealing']:continue
            if data['turn']:
                if data['phase']==5:click('exchange',r)
                elif data['phase']==2:click('stand' if data['game']=='blackjack' else 'roll' if data['game']=='dice' else 'next' if data['game']=='russian' else 'call',r)
        time.sleep(.15)
    raise AssertionError('The UI hand did not settle')
