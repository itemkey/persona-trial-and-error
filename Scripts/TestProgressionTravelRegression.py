"""Keep existing Shooting and forest transport working with the new hub lift."""
from phase4_checks import *
checks=[]
def check(n,p,t=20):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def depart(trial):
    approach_hub_terminal();time.sleep(.3);send(op='decision',accept=True,trialId=trial)
    check(trial+' loads',lambda:state()['run']['phase']==1 and state()['run']['loaded'],45)
    send(op='board');time.sleep(.3);send(op='lift')
    check(trial+' physically carries both players',lambda:state()['run']['lift']==2 and all(vec(c['position'])[2]<-12000 and not c['dead'] for c in state()['characters'] if not c['npc']),25)
try:
    depart('Shooting')
    check('Existing wave starts',lambda:state()['run']['phase']==2 and state()['run']['remainingNPC']>0)
    for role in range(len([c for c in state()["characters"] if not c["npc"] and not c["offline"]])):send(op='kill_player',player=state(role)['localPlayer'])
    check('Shooting failure returns to the new hub',lambda:state()['run']['phase']==0 and not me()['dead'],15)
    depart('SurvivalAgility')
    check('Existing forest starts',lambda:state()['run']['phase']==7,30)
    send(op='board');time.sleep(.3);send(op='lift')
    check('Forest extraction returns both players',lambda:state()['run']['phase']==0 and all(vec(c['position'])[2]>0 and not c['dead'] for c in state()['characters'] if not c['npc']),30)
finally:report('progression-travel-regression',checks)
