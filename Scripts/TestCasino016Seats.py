"""Authored default views and exits for all twenty physical seats."""
from session016_checks import *
checks=[];views=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('Host ready',lambda:bool(me()));enter(1)
    for index in range(5):
        for seat in range(4):
            sit(index=index,seat=seat)
            if tab(index)['phase']==4:click('again')
            check('Seat %d/%d has a live compact panel'%(index,seat),lambda:me()['casinoTable']==index and state()['tableUI']['view']['phase']==0)
            check('Seat %d/%d feet at floor and pelvis on cushion'%(index,seat),lambda:abs(vec(me()['footL'])[2]-(vec(tab(index)['position'])[2]+11.34))<2 and abs(vec(me()['legL'])[2]-(vec(tab(index)['position'])[2]+65))<2)
            cam=me()['view'];views.append(dict(table=index,seat=seat,camera=me()['camera'],rotation=cam))
            if seat==0:screenshot('seat-%d-default'%index)
            click('leave');check('Seat %d/%d exits onto the floor'%(index,seat),lambda:me()['casinoTable']==-1 and -12530<vec(me()['position'])[2]<-12490)
finally:report('casino016-seats',checks,fixtures=['Scenario entry and approach positioning; chairs and exits use real input'],views=views)
