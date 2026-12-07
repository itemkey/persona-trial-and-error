"""Check normal four-player arrival, the marked terminal corner, and old saves."""
import math,shutil
from phase4_checks import *
checks=[];OUT=ROOT/'.work/HubFront';OUT.mkdir(parents=True,exist_ok=True)
def check(name,test,seconds=15):
    wait(test,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def terminal(role=0):return next(h for h in state(role)['hub'] if h['id']=='HubTrialTerminal')
def shot(name):
    p=ROOT/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime if p.exists() else 0
    send(op='shot');wait(lambda:p.exists() and p.stat().st_mtime>stamp,20);shutil.copy2(p,OUT/(name+'.png'))
def aim(point):
    eye=vec(me()['camera']);d=[point[i]-eye[i] for i in range(3)]
    send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def correct_terminal():return all(vec(terminal(i)['position'])==[-445.,-400.,0.] for i in range(4))
try:
    check('Four participants connected',lambda:all(bool(me(i)) for i in range(4)),60)
    check('All four normally spawn in front of the lift',lambda:all(abs(vec(me(i)['position'])[1]+1000)<3 and 80<vec(me(i)['position'])[2]<105 and not me(i)['dead'] for i in range(4)))
    check('Four spawn points do not overlap',lambda:len({round(vec(me(i)['position'])[0]) for i in range(4)})==4)
    check('Every player faces the lift',lambda:all(abs(me(i)['yaw']-math.degrees(math.atan2(1000,-vec(me(i)['position'])[0])))<2 for i in range(4)))
    check('Terminal is at the marked near-right corner on all peers',correct_terminal)
    shot('normal_spawn')
    # Walk from the actual spawn across the floor to the relocated terminal.
    target=[-460,-510,95];aim(target);send(op='key',key='W',held=True)
    try:check('Front arrival has a walkable approach to the terminal',lambda:math.dist(vec(me()['position'])[:2],target[:2])<45,15)
    finally:send(op='key',key='W',held=False)
    time.sleep(.3);aim([-445,-433,160]);send(op='key',key='E',held=True);send(op='key',key='E',held=False)
    check('Relocated terminal opens through E',lambda:state()['terminalOpen'])
    send(op='ui_click',text='Закрыть · Tab / Esc')
    send(op='restore_legacy_terminal');time.sleep(.4);check('Old saved position cannot move the terminal back',correct_terminal)
    send(op='save');time.sleep(.5);slot=state()['sector'];old=state()['localPlayer'];saved=vec(me()['position']);send(op='load_sector',slot=slot)
    check('Saved hub loads into a new world',lambda:state()['localPlayer']>=0 and state()['localPlayer']!=old and bool(me()),30)
    address='127.0.0.1:'+os.environ.get('PERSONA_TEST_PORT','7777')
    for role in range(1,4):send(role,op='connect',address=address)
    check('Other three players reconnect',lambda:all(bool(me(i)) for i in range(4)),30)
    check('Terminal remains in the new position after loading',correct_terminal)
    check('Loading preserves the player location',lambda:math.dist(vec(me()['position']),saved)<10)
finally:report('hub-front-arrival',checks)
