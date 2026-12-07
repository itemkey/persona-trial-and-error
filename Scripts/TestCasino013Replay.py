"""Ready request replay and admin refund use real production RPC validation."""
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def tab(index=0):return next(t for t in state()['tables'] if t['index']==index)
def chips(role=0):return sum(s['quantity'] for s in me(role)['slots'] if s['definition']=='DA_CasinoChip')
def move(op,value=0,role=0,**kw):send(role,op='table',table=0,move=op,value=value,**kw);time.sleep(.25)
try:
    check('Two peers are connected',lambda:peers_ready(2),45)
    for role in [0,1]:
        if me(role).get('casinoTable',-1)>=0:send(role,op='table',table=me(role)['casinoTable'],move='leave',value=0)
    check('Card table lobby is available',lambda:tab()['phase']==0,40)
    for role in [0,1]:
        p=vec(tab()['position']);place(role,p[0]+(-110 if role==0 else 110),p[1]+127,p[2]+95);time.sleep(.4);move('sit',role,role)
    move('choose',0);before=[chips(i) for i in [0,1]];revision=tab()['revision'];move('ready',revision=revision)
    check('First readiness reserves exactly ten chips',lambda:chips()==before[0]-10)
    move('ready');check('Cancellation returns the reserve',lambda:chips()==before[0] and not tab()['seats'][0]['ready'])
    move('ready',revision=revision);check('A replay cannot charge readiness again',lambda:chips()==before[0] and not tab()['seats'][0]['ready'])
    move('ready');move('ready',role=1);check('A fresh ready request still starts a hand',lambda:tab()['phase']==2,15)
    send(op='admin_action',action='casino_reset');check('Host reset refunds an active physical table',lambda:tab()['phase']==0 and [chips(i) for i in [0,1]]==before)
    send(op='admin_action',action='casino_reset');time.sleep(.4);check('Repeated reset cannot duplicate refunds',lambda:[chips(i) for i in [0,1]]==before)
    move('ready');move('ready',role=1);check('Second active hand starts',lambda:tab()['phase']==2,15)
    send(1,op='admin_action',action='casino_reset');time.sleep(.5);check('A guest cannot reset the host table',lambda:tab()['phase']==2)
    send(op='admin_action',action='casino_reset');wait(lambda:tab()['phase']==0)
    for role in [0,1]:move('leave',role=role)
finally:report('casino013-replay',checks,fixtures=['Pre-existing diagnostic chips only'])
