"""Stack identity and a full-inventory cashout, with explicit diagnostic funds."""
from tableplay014_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    if me()['casinoTable']>=0:tap('E')
    send(op='clear_inventory');time.sleep(.4);send(op='admin_action',action='give',argument='/Game/Persona/Progression/DA_Banknote.DA_Banknote',value=999);time.sleep(.4)
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_Banknote');send(op='slot',value=slot);time.sleep(.2);identity=held()['itemId'];send(op='drop')
    check('Dropping 999 bills creates one stack with the same identity',lambda:not any(s['definition']=='DA_Banknote' for s in me()['slots']) and len([i for i in state()['props'] if i['itemId']==identity and i['quantity']==999])==1)
    send(op='drop');time.sleep(.3);check('A second release cannot split or duplicate the stack',lambda:len([i for i in state()['props'] if i['itemId']==identity])==1)
    give(600);sit();drag('Pocket','rack');check('100 chips escrowed before capacity test',lambda:participant()['stack']==100 and coins()==500)
    give(499);send(op='admin_action',action='give',argument='/Game/Persona/Items/DA_Shotgun.DA_Shotgun',value=7);time.sleep(.5)
    check('All eight inventory slots occupied',lambda:coins()==999 and len(me()['slots'])==8 and all(s['definition']!='None' for s in me()['slots']))
    tap('E');check('Cashout waits when no inventory space exists',lambda:me()['casinoTable']==-1 and participant()['pending']==100 and coins()==999)
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_Shotgun');send(op='slot',value=slot);time.sleep(.2);send(op='drop');time.sleep(.3)
    place(0,-420,-437.5,-12505,yaw=180);time.sleep(.4);eye=vec(me()['camera']);d=[-558-eye[0],-437.5-eye[1],-12488-eye[2]];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.2);send(op='interact')
    check('Cashier returns the pending stack after a slot is freed',lambda:coins()==1099 and participant()['pending']==0 and 'cashierUI' in state())
    tap('E');send(op='interact');time.sleep(.5);check('Reopening the cashier does not repeat the cashout',lambda:coins()==1099 and participant()['pending']==0);tap('E')
    send(op='save');check('Currency state saves cleanly',lambda:not state()['saveError'])
finally:report('currency014-edges',checks,fixtures=['Admin bills/chips and seven guns','Participant placement','Dropped fixture stacks remain in the test sector'])
