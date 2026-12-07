"""Train lock feedback UI, ownership, failure deadline and exact saved phase."""
from lock013_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Four peers ready',lambda:peers_ready(4),45)
    for r in range(4):send(r,op='vehicle',id='',action='control',move='exit',value=0)
    time.sleep(.5)
    if state()['run']['phase']!=0:send(op='admin_action',action='abort');wait(lambda:state()['run']['phase']==0)
    send(op='admin_action',action='start',argument='TrainHeist');check('Train arrival with all passengers',lambda:state()['run']['phase']==10 and state()['run']['lift']==2,50)
    check('A locked mission car exists',lambda:any(v['locked'] and not v['owned'] for v in state()['vehicles']))
    identity=next(v['id'] for v in state()['vehicles'] if v['locked'] and not v['owned']);car=lambda:next(v for v in state()['vehicles'] if v['id']==identity)
    check('Other clients receive no lock secret',lambda:all('hackSequence' not in v for v in state(1)['vehicles']))
    send(op='admin_action',action='clock');p=vec(car()['position']);place(0,p[0]+30,p[1]-170,p[2]+95);time.sleep(.5)
    probes=play_lock(identity,save_once=True)
    check('Feedback lock and ignition completed with real keys',lambda:not car()['locked'] and car()['hackPhase']==2)
    send(op='progression',action='casino',round='vehicle:'+identity,step=0,move='tension',value=0);check('Old lock request cannot relock or duplicate car',lambda:not car()['locked'] and len([v for v in state()['vehicles'] if v['id']==identity])==1)
    send(op='admin_action',action='abort');check('Train can be retried',lambda:state()['run']['phase']==0)
    send(op='admin_action',action='start',argument='TrainHeist');check('Second train arrival',lambda:state()['run']['phase']==10 and state()['run']['lift']==2,50)
    second=next(v for v in state()['vehicles'] if v['locked']);p=vec(second['position']);place(0,p[0]+30,p[1]-170,p[2]+95);time.sleep(.4);send(op='heist_fixture',elapsed=61);send(op='vehicle',id=second['id'],action='panel');time.sleep(.5)
    check('Expired lock deadline cannot be bypassed by reopening',lambda:'lock' not in state() and next(v for v in state()['vehicles'] if v['id']==second['id'])['locked'])
    send(op='admin_action',action='abort');check('Returns to hub after failed preparation',lambda:state()['run']['phase']==0)
finally:report('lock013',checks,fixtures=['Admin scenario launch and clock pause','Participant placement','Elapsed-time fixture for the failed 60-second deadline'],probes=locals().get('probes',[]))
