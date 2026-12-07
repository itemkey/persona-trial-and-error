"""Actual E traces and UI acceptance on a fresh two-peer diagnostic hub.

No terminal-open, trial-decision or lift bypass commands are used.
"""
import math,shutil
from phase4_checks import *
checks=[]
def check(name,predicate,seconds=15):
    wait(predicate,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def key(role=0,name='E'):
    send(role,op='key',key=name,held=True);send(role,op='key',key=name,held=False)
def control(role,kind):
    return next(h for h in state(role)['hub'] if h['id']==('HubTrialTerminal' if kind=='terminal' else 'HubControl_'+kind))
def aim_control(role,kind):
    c=control(role,kind);p=vec(c['position'])
    p[1]-=33 if kind=='terminal' else 20.2;p[2]+=160 if kind=='terminal' else 104 if kind=='depart' else 123
    eye=vec(me(role)['camera']);d=[p[i]-eye[i] for i in range(3)]
    send(role,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))))
    check(('Host' if role==0 else 'Client')+' aims at '+kind,lambda:me(role)['interactionActor']==control(role,kind)['actor'])
def approach(role,kind='terminal'):
    p=vec(control(role,kind)['position']);place(role,p[0]-15,p[1]-110,p[2]+95);time.sleep(.8);aim_control(role,kind)
def screenshot(name):
    if not os.environ.get('PERSONA_RENDER_VERIFY'):return
    p=ROOT/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime if p.exists() else 0
    send(op='shot');wait(lambda:p.exists() and p.stat().st_mtime>stamp,25)
    shutil.copy2(p,ROOT/'.work/HubTerminal'/('game_'+name+'.png'))
def attached(role):
    hs=state(role)['hub'];lift=vec(next(h for h in hs if h['id']=='ProgressionLift')['position'])
    return all(abs(vec(h['position'])[2]-lift[2])<1 for h in hs if h['id'].startswith('HubControl_')) and abs(vec(control(role,'terminal')['position'])[2])<1
try:
    check('Two connected players in fresh hub',lambda:len([c for c in state()['characters'] if not c['npc'] and not c['offline']])==2 and state()['run']['phase']==0,60)
    check('Separate terminal at the near-right corner',lambda:set(h['id'] for h in state()['hub'])=={'ProgressionLift','HubTrialTerminal','HubControl_depart','HubControl_return'} and vec(control(0,'terminal')['position'])[0]<-390 and vec(control(0,'terminal')['position'])[1]<-300)
    approach(0);screenshot('terminal')
    approach(0,'depart');screenshot('arrows');key();time.sleep(.5)
    check('Departure cannot start without chosen trial',lambda:state()['run']['phase']==0 and state()['run']['lift']==0 and not state()['terminalOpen'])
    aim_control(0,'return');key();time.sleep(.5)
    check('Return button cannot depart from hub',lambda:state()['run']['lift']==0)
    approach(0,'terminal');key();check('Freestanding terminal opens with E',lambda:state()['terminalOpen'])
    send(op='ui_click',text='Предмет: Верстак');check('Workbench search shows three sources',lambda:set(state()['ui']['trials'])=={'Construction','Casino','WorkbenchLater'})
    screenshot('search');send(op='ui_click',text='Закрыть · Tab / Esc')
    place(0,-80,50,95);time.sleep(.4);approach(1);key(1);check('Remote player opens terminal with E',lambda:state(1)['terminalOpen'])
    send(1,op='ui_text',field='trial',text='Казино');check('Casino selected through search',lambda:state(1)['ui']['selected']=='Casino')
    send(1,op='ui_click',text='Принять испытание');check('Server accepts trial from remote terminal UI',lambda:state()['run']['phase']==1 and state()['run']['loaded'],45)
    send(1,op='ui_click',text='Закрыть · Tab / Esc');time.sleep(.4);approach(1,'depart');key(1)
    check('Departure button starts lift',lambda:state()['run']['lift']==1)
    check('Arrows travel; freestanding terminal remains in hub on both peers',lambda:all(attached(role) for role in [0,1]) and vec(control(0,'depart')['position'])[2]<-1000)
    check('Both arrive at casino',lambda:state()['run']['lift']==2 and all(vec(me(role)['position'])[2]<-12000 for role in [0,1]),25)
    approach(1,'depart');key(1);time.sleep(.5);check('Departure button cannot return from trial',lambda:state()['run']['lift']==2)
    # Reload at the lower dock: authored offsets must not be replaced by saved world positions.
    old=state()['localPlayer'];slot=state()['sector'];send(op='save');time.sleep(.5);send(op='load_sector',slot=slot)
    check('Saved trial restores in a new world',lambda:state()['localPlayer']>=0 and state()['localPlayer']!=old and bool(me()),30)
    send(1,op='connect',address='127.0.0.1:'+os.environ.get('PERSONA_TEST_PORT','7777'));check('Remote player reconnects',lambda:bool(me(1)) and state(1).get('run',{}).get('lift')==2,30)
    check('Arrows restore below and terminal stays in hub',lambda:state()['run']['loaded'] and all(attached(role) and vec(control(role,'depart')['position'])[2]<-12000 for role in [0,1]),30)
    place(1,-80,50,-12505);time.sleep(.4);approach(0,'return');key()
    check('Return button starts ascent',lambda:state()['run']['lift']==3)
    check('Both players and controls return to hub',lambda:state()['run']['phase']==0 and all(attached(role) and vec(me(role)['position'])[2]>0 for role in [0,1]),25)
    approach(0);key();check('Terminal opens after returning',lambda:state()['terminalOpen'])
    send(op='ui_click',text='Закрыть · Tab / Esc')
finally:report('hub-terminal',checks)
