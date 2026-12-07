"""Run after TestWorkbenchProgression, on its live diagnostic world."""
import math
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def aim(point):
    eye=vec(me()['camera']);d=[point[i]-eye[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def action(move,value=0,round=None,step=None):
    p=state()['progression'];send(op='progression',action='casino',round=round if round is not None else p['round'],step=step if step is not None else p['step'],move=move,value=value);time.sleep(.3)
def assembly(part,expected):
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_WB_'+str(part));send(op='slot',value=slot)
    pos=vec(state()['progression']['position']);place(0,pos[0],pos[1]-180,95);time.sleep(.4)
    for z in [90,95,110,40]:
        aim([pos[0],pos[1],z]);send(op='interact');time.sleep(.3)
        if state()['progression']['installed']==expected:break
    check('Assembly mask '+str(expected),lambda:state()['progression']['installed']==expected)
try:
    send(op='admin_give',item='/Game/Persona/Progression/DA_WB_1.DA_WB_1',quantity=1)
    check('Duplicate fixture granted',lambda:any(s['definition']=='DA_WB_1' for s in me()['slots']))
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_WB_1');send(op='slot',value=slot);send(op='progression',action='build',yaw=0);time.sleep(.4)
    check('Duplicate does not consume or count',lambda:state()['progression']['installed']==1 and any(s['definition']=='DA_WB_1' for s in me()['slots']))
    send(op='drop');time.sleep(.3);assembly(2,3)
    send(op='save');time.sleep(.3);slot=state()['sector'];old_player=state()['localPlayer'];send(op='load_sector',slot=slot)
    check('New saved world is active',lambda:state()['localPlayer']>=0 and state()['localPlayer']!=old_player and bool(me()),30)
    check('Cold world restore keeps construction and delivery',lambda:state()['progression']['installed']==3 and state()['progression']['delivered']==3,30)
    for role in range(1,4):send(role,op='connect',address='127.0.0.1:'+os.environ.get('PERSONA_TEST_PORT','7777'))
    check('Peers reconnect to restored world',lambda:all(state(i).get('progression',{}).get('installed')==3 for i in range(4)),25)
    check('Restored cash is conserved',lambda:any(s['definition']=='DA_Banknote' and s['quantity']>0 for s in me()['slots']))
    # The third piece is deliberately only reachable through opt-in diagnostics.
    send(op='admin_give',item='/Game/Persona/Progression/DA_WB_3.DA_WB_3',quantity=1);send(op='progression',action='fixture',delivered=7);time.sleep(.4);assembly(3,7)
    check('Completed workbench replicated',lambda:all(state(i)['progression']['installed']==7 for i in range(4)),20)
finally:report('workbench-progression-edges',checks)
