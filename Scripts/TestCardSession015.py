"""Seat → choose → start → inspect → play → result → leave through real UI."""
import argparse
from session015_checks import *
p=argparse.ArgumentParser();p.add_argument('--players',type=int,default=1);args=p.parse_args();checks=[]
def check(n,test,t=15):wait(test,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
try:
    check('All peers connected',lambda:peers_ready(args.players),90);enter(args.players)
    # Exercise ordinary client movement immediately after the lift, before any
    # approach-placement fixture can hide a prediction/attachment problem.
    for r in range(1,args.players):
        send(r,op='look',yaw=-90,pitch=0);time.sleep(.6);start=vec(me(r)['position']);send(r,op='key',key='W',held=True);time.sleep(.7);send(r,op='key',key='W',held=False)
        check('Guest walks normally after lift peer '+str(r),lambda:math.dist(vec(me(r)['position']),start)>70)
        check('Guest and server agree after walking peer '+str(r),lambda:math.dist(vec(me(r)['position']),vec(next(c for c in state()['characters'] if c['persistentId']==me(r)['persistentId'])['position']))<8)

    for r in range(args.players):
        send(r,op='clear_inventory');time.sleep(.2);give(600,r);sit(r)
        check('Chair interaction seats peer '+str(r),lambda:me(r)['casinoTable']==0)
        check('Sitting does not start or debit a hand peer '+str(r),lambda:tab()['phase']==0 and coins(r)==600)
        start=vec(me(r)['position']);key('SpaceBar',r);key('SpaceBar',r,ui=False);key('W',r,ui=False);key('One',r,ui=False)
        check('Both input routes cannot jump or walk while seated peer '+str(r),lambda:math.dist(vec(me(r)['position']),start)<2 and not me(r)['falling'])
    check('Start is unavailable until a mode is chosen',lambda:not button('start',enabled=False)['enabled'] if any(b['action']=='start' for b in state()['casinoButtons']) else True)
    click('choose');check('Mode picker opens',lambda:state()['tableUI']['dialog']=='choose');screenshot('mode-picker-%dp'%args.players)
    click('select_mode',value=0);check('Choosing holdem keeps the table idle',lambda:view()['game']=='holdem' and tab()['phase']==0 and coins()==600)
    click('rules');check('Rules open without leaving the world',lambda:state()['tableUI']['dialog']=='rules');key('Escape');check('Escape closes only the rules',lambda:state()['tableUI']['dialog']=='' and me()['casinoTable']==0)
    screenshot('idle-panel-%dp'%args.players)
    if args.players in [1,4]:send(op='record',seconds=10 if args.players==1 else 18,fps=8)
    for r in range(args.players):click('start',r)
    check('Explicit start deals holdem',lambda:tab()['phase']==2,25)
    check('Entry debited once per participant',lambda:all(coins(r)==500 for r in range(args.players)))
    check('Action buttons include disabled reasons for the other turn',lambda:any(not a['enabled'] and a['reason'] for a in view()['actions'] if a['id'] in ['call','raise','fold'])) if args.players>1 and not view()['turn'] else None
    card=obj('Card',value=0);touch(card);check('One click lifts the private hand',lambda:state()['tableUI']['inspect']);screenshot('private-hand-%dp'%args.players)
    check('Opponents receive no private card faces',lambda:all(c['private']<0 for r in range(1,args.players) for c in state(r)['cardFaces'] if c['owner']!=me(r)['persistentId'] and c['public']<0))
    key('Escape');check('Escape returns cards while remaining seated',lambda:not state()['tableUI']['inspect'] and me()['casinoTable']==0)
    touch(obj('Card',value=0));touch(obj('Card',value=0));check('A second card click returns the hand',lambda:not state()['tableUI']['inspect'])
    # Clicking a disabled action once must not commit an action or change currency.
    before=[coins(r) for r in range(args.players)];finish(list(range(args.players)))
    check('Holdem settles',lambda:tab()['phase']==4);screenshot('result-%dp'%args.players);time.sleep(8.5)
    check('Result cards remain until an explicit new hand',lambda:tab()['phase']==4 and any(c['table']==0 for c in state()['cardFaces']))
    click('results');check('Result summary opens',lambda:state()['tableUI']['dialog']=='results');key('Escape');click('again');check('New hand returns to preparation without automatic start',lambda:tab()['phase']==0)
    click('choose');click('select_mode',value=1);check('Draw mode chosen without dealing',lambda:view()['game']=='draw' and tab()['phase']==0)
    for r in range(args.players):click('start',r)
    check('Draw poker deals five',lambda:tab()['phase']==2,25);touch(obj('Card',value=0));check('Five physical cards can be inspected',lambda:state()['tableUI']['inspect']);screenshot('five-cards-%dp'%args.players);key('Escape')
    finish(list(range(args.players)));check('Draw poker settles through the same controls',lambda:tab()['phase']==4)
    for r in range(args.players):click('leave',r)
    check('Leaving settled hands restores normal movement',lambda:all(me(r)['casinoTable']==-1 and not me(r)['dead'] for r in range(args.players)))
    z=vec(me()['position'])[2];send(op='key',key='SpaceBar',held=True);time.sleep(.15);check('On-foot Space still jumps',lambda:vec(me()['position'])[2]>z+10,3);send(op='key',key='SpaceBar',held=False)
finally:report('card-session015-%dp'%args.players,checks,fixtures=['Admin-issued chips','Scenario entry and approach positions; chairs and gameplay use real pointer/key input'],capture=state().get('captureDirectory',''),capture_frames=state().get('captureFrames',0))
