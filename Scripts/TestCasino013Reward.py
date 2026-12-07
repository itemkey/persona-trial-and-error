"""Final shared victory, full-inventory award and physical extraction/assembly."""
import math
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tab():return next(t for t in state()['tables'] if t['index']==1)
def action(move,value=0,role=0,**kw):send(role,op='table',table=1,move=move,value=value,**kw);time.sleep(.25)
def aim(p):
    e=vec(me()['camera']);d=[p[i]-e[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
def assemble(part,mask):
    i=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_WB_'+str(part));send(op='slot',value=i);p=vec(state()['progression']['position']);place(0,p[0],p[1]-180,95);time.sleep(.4);aim([p[0],p[1],90]);send(op='interact');check('Workbench installed mask '+str(mask),lambda:state()['progression']['installed']==mask)
try:
    reconnect_peers(4);check('Workbench has the delivered construction node',lambda:state()['progression']['installed']==1 and state()['progression']['delivered']&1)
    if state()['run']['phase']!=0:send(op='admin_action',action='abort');wait(lambda:state()['run']['phase']==0)
    send(op='clear_inventory');send(op='admin_action',action='start',argument='Casino');check('Casino reached',lambda:state()['run']['phase']==9 and state()['run']['lift']==2,50)
    for role,seat in [(0,0),(1,1)]:
        send(op='admin_action',action='give',argument='/Game/Persona/Casino/DA_CasinoChip.DA_CasinoChip',value=200,player=state(role)['localPlayer']);p=vec(tab()['position']);place(role,p[0]+(-110 if seat==0 else 110),p[1]+127,p[2]+95);time.sleep(.4);action('sit',seat,role)
    send(op='progression',action='fixture',wins=27);action('ready');action('ready',role=1);check('Dice begins with both players',lambda:tab()['phase']==1,18)
    action('fixture',results=[1,1]+[6]*12)
    send(op='admin_action',action='give',argument='/Game/Persona/Items/DA_Shotgun.DA_Shotgun',value=8);time.sleep(.4)
    check('Award owner inventory is full',lambda:all(s['definition']!='None' for s in me()['slots']))
    check('Last new win completes shared progress',lambda:state()['progression']['wins']==31 and tab()['phase']==4)
    check('Detail waits rather than spilling or duplicating',lambda:not any(p['definition']=='DA_WB_2' for p in state()['props']))
    send(op='slot',value=7);time.sleep(.2);send(op='drop');time.sleep(.3);action('claim');check('First simultaneous winner receives pending detail',lambda:any(s['definition']=='DA_WB_2' for s in me()['slots']) and not any(s['definition']=='DA_WB_2' for s in me(1)['slots']))
    action('claim');check('Replayed claim never creates a second detail',lambda:len([p for p in state()['props'] if p['definition']=='DA_WB_2'])==1)
    check('Detail is not delivered while still in casino',lambda:not(state()['progression']['delivered']&2))
    for role in [0,1]:action('leave',role=role)
    send(op='board');time.sleep(.4);send(op='lift');check('Physical return records casino detail',lambda:state()['run']['phase']==0 and state()['progression']['delivered']==3,30)
    assemble(2,3)
    send(op='terminal');time.sleep(.4);send(op='ui_text',field='trial',text='верстак');time.sleep(.3);send(op='ui_click',text='Третье испытание — позже');check('Third trial remains unavailable in ordinary catalog',lambda:state()['ui']['selected']=='WorkbenchLater' and not state()['ui']['acceptEnabled']);send(op='ui_click',text='Закрыть · Tab / Esc');time.sleep(.3)
    # The sole third node is explicit diagnostic setup, never ordinary loot.
    send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_WB_3.DA_WB_3',value=1);time.sleep(.4)
    if not any(s['definition']=='DA_WB_3' for s in me()['slots']):send(op='slot',value=6);time.sleep(.2);send(op='drop');time.sleep(.3);send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_WB_3.DA_WB_3',value=1);time.sleep(.4)
    send(op='progression',action='fixture',delivered=7);assemble(3,7)
    slot=state()['sector'];old=state()['localPlayer'];send(op='save');time.sleep(.4);send(op='load_sector',slot=slot);check('Completed workbench survives loading',lambda:state()['localPlayer']!=old and bool(me()) and state()['progression']['installed']==7,40);reconnect_peers(4)
    check('All clients restore completed assembly',lambda:all(state(i)['progression']['installed']==7 for i in range(4)))
finally:report('casino013-reward',checks,fixtures=['Four prior casino victory bits','Known dice results for simultaneous final victories','Host-issued chips and inventory fillers','Third workbench node and delivery bit exclusively diagnostic'])
