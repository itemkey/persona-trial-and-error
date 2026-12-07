"""Cashier dialogue/alignment, physical hand-over and post-debit capacity."""
from session016_checks import *
checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def approach():
    place(0,-420,-430,-12506,yaw=180);time.sleep(.4);look([-558,-437.5,-12455]);key('E',ui=False);wait(lambda:'cashierUI' in state());time.sleep(.5)
def close():key('E');wait(lambda:'cashierUI' not in state())
def target(name):return next(p for p in state()['tableTargets'] if p['table']==-1 and p['name']==name)
def handover(kind,where,amount):
    at=dict(obj(kind,index=-1));at['x']+=12;mouse(at,'move');mouse(at,'down',True);wait(lambda:state()['cashierUI']['drag']==kind);current=state()['cashierUI']['amount']
    if current!=amount:mouse(at,'wheel',True,wheel=(amount-current)/10)
    to=target(where);mouse(to,'move',True);time.sleep(.4);mouse(to,'up');time.sleep(.6)
try:
    check('Host connected',lambda:bool(me()));enter(1);send(op='clear_inventory');time.sleep(.4)
    approach();check('Empty inventory opens a short dialogue',lambda:state()['cashierUI']['dialog']=='talk');screenshot('cashier-empty')
    check('Player aligned at the authored exchange position',lambda:math.dist(vec(me()['position']),[-483,-437.5,-12506])<2)
    click('close_dialog');check('Closing the dialogue keeps the counter usable',lambda:state()['cashierUI']['dialog']=='');close()
    give(300,bills=True);approach();check('Bills suppress the empty-inventory warning',lambda:state()['cashierUI']['dialog']=='')
    touch(target('clerk'));check('Clicking the clerk starts a short conversation',lambda:state()['cashierUI']['dialog']=='talk');screenshot('cashier-conversation');click('close_dialog')
    handover('CashBills','clerk',100);check('Bills grabbed away from centre and exchanged once',lambda:coins(bills=True)==200 and coins()==100)
    handover('CashChips','cashier',100);check('Chips on the supported tray return bills',lambda:coins(bills=True)==300 and coins()==0);close()
    send(op='clear_inventory');time.sleep(.3);give(999,bills=True);send(op='admin_action',action='give',argument='/Game/Persona/Items/DA_Shotgun.DA_Shotgun',value=7);time.sleep(.4)
    check('Capacity fixture fills eight slots',lambda:len(me()['slots'])==8 and all(x['definition']!='None' for x in me()['slots']))
    approach();handover('CashBills','clerk',100)
    check('A partial exchange cannot consume bills without target capacity',lambda:coins(bills=True)==999 and coins()==0 and state()['cashierUI']['dialog']=='talk');screenshot('cashier-no-space');click('close_dialog')
    # Exchanging the whole source stack frees its own inventory slot.
    at=obj('CashBills',index=-1);mouse(at,'move');mouse(at,'down',True);wait(lambda:state()['cashierUI']['drag']=='CashBills');mouse(at,'wheel',True,wheel=90);to=target('cashier');mouse(to,'move',True);mouse(to,'up');time.sleep(.6)
    check('Whole-stack exchange uses the slot freed by debit',lambda:coins()==999 and coins(bills=True)==0)
    close();approach();check('Chips alone do not trigger the empty warning',lambda:state()['cashierUI']['dialog']=='');close();send(op='save');check('Cashier state saves',lambda:not state()['saveError'])
finally:report('casino016-cashier',checks,fixtures=['Admin currency and seven guns','Approach positions; E, dialogues and hand-over use real input'])
