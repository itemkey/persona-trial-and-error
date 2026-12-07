"""Walking prediction must resume on every peer after leaving seats and lift."""
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Four connected players in the hub',lambda:peers_ready(4) and state()['run']['phase']==0,45)
    for role in range(4):place(role,-2000,-1100+role*160,95,yaw=0)
    time.sleep(.8);origin=[vec(me(i)['position']) for i in range(4)]
    for role in range(4):send(role,op='move',x=1,y=0)
    time.sleep(1)
    for role in range(4):send(role,op='move',x=0,y=0)
    for role in range(4):
        check('Peer %d can walk after the external frame'%role,lambda role=role:vec(me(role)['position'])[0]>origin[role][0]+200)
    def authoritative():
        host=state()
        for role in range(4):
            own=me(role);server=next(c for c in host['characters'] if not c['npc'] and c['id']==own['id'])
            if abs(vec(own['position'])[0]-vec(server['position'])[0])>80:return False
        return True
    check('Walking positions converge on the server',authoritative)
finally:
    for role in range(4):send(role,op='move',x=0,y=0)
    report('external-frame013',checks,fixtures=['Participant positions only; normal walking input and replication'])
