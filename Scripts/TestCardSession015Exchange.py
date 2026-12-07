"""Choose individual physical cards through their projected exchange controls."""
import argparse
from session015_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def owncards(r):return {c['index']:c['private'] for c in state(r)['cardFaces'] if c['owner']==me(r)['persistentId'] and c['table']==0}
try:
    check('Peers ready',lambda:peers_ready(args.players),60);enter(args.players)
    for r in range(args.players):
        give(200,r);sit(r)
        if r==0 and tab()['phase']==4:click('again')
    click('choose');click('select_mode',value=1)
    for r in range(args.players):click('start',r)
    check('Draw hand dealt',lambda:tab()['phase']==2,30)
    for _ in range(120):
        if tab()['phase']==5:break
        for r in range(args.players):
            v=view(r)
            if v['turn'] and v['phase']==2 and v['stage']=='Actions' and not state(r)['tableUI']['waiting']:click('call',r)
        time.sleep(.15)
    check('Exchange stage reached',lambda:tab()['phase']==5)
    for _ in range(120):
        if tab()['phase']!=5:break
        for r in range(args.players):
            v=view(r)
            if not (v['turn'] and v['phase']==5 and v['stage']=='Actions') or state(r)['tableUI']['waiting']:continue
            before=owncards(r);touch(obj('Card',r,value=0),r);check('Hand opens independently of a betting action peer '+str(r),lambda:state(r)['tableUI']['inspect'])
            click('Card',r,value=0);check('First card selected peer '+str(r),lambda:view(r)['selection']==1)
            click('Card',r,value=4);check('Second card selected without a pause peer '+str(r),lambda:view(r)['selection']==17)
            screenshot('exchange-%dp-peer%d'%(args.players,r),r)
            click('exchange',r);check('Only the two chosen cards are replaced peer '+str(r),lambda:len(owncards(r))==5 and all(owncards(r)[i]==before[i] for i in [1,2,3]) and all(owncards(r)[i]!=before[i] for i in [0,4]))
            key('Escape',r)
        time.sleep(.15)
    finish(list(range(args.players)));check('Hand with selected exchanges settles',lambda:tab()['phase']==4)
    for r in range(args.players):click('leave',r)
finally:report('card-session015-exchange-%dp'%args.players,checks,fixtures=['Admin chips and approach positions; selection, confirmation and exit use real pointer input'])
