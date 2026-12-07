"""Exercise all six orientations with declared server result fixtures."""
from session016_checks import *
checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Solo test ready',lambda:bool(me()));enter(1);reset();give(100);sit(index=1,seat=0)
    for lap,results in enumerate([[1,6,2,5],[2,5,3,4],[3,4,1,6]]):
        if lap:click('again')
        click('start');wait(lambda:tab(1)['phase']==2,20);send(op='table',table=1,move='fixture',results=results);time.sleep(.25);click('roll');wait(lambda:tab(1)['phase']==4,20);click('inspect')
        check('Dice result fixture '+str(lap)+' is physical',lambda:sorted(o['value'] for o in state()['tableObjects'] if o['role']=='Die' and o['table']==1)==sorted(results))
        floor=vec(tab(1)['position'])[2]+82.2
        check('All oriented corners supported '+str(lap),lambda:all(vec(o['bottom'])[2]>=floor-.05 for o in state()['tableObjects'] if o['role']=='Die' and o['table']==1))
        screenshot('dice-six-faces-'+str(lap));key('Escape')
    click('leave');check('Dice inspection cleanup on exit',lambda:me()['casinoTable']==-1 and 'tableUI' not in state())
finally:report('casino016-dice-faces',checks,fixtures=['Admin chips, approach, three known dice result sets cover every physical face. Roll/inspection/exit use actual UI input.'])
