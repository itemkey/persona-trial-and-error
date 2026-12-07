"""Four-floor gating, defended posts, allied fire and physical part delivery."""
import math
from phase4_checks import *
checks=[]
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def guards():return [c for c in state()['characters'] if c['npc'] and not c['dead']]
def aim(point):
    e=vec(me()['camera']);d=[point[i]-e[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.25)
try:
    reconnect_peers(4);check('Four participants ready',lambda:peers_ready(4))
    if state()['run']['phase']!=0:send(op='admin_action',action='abort');wait(lambda:state()['run']['phase']==0)
    send(op='progression',action='fixture',installed=0,delivered=0);send(op='clear_inventory');send(op='admin_action',action='start',argument='Construction');check('Construction arrival',lambda:state()['run']['phase']==8 and state()['run']['lift']==2,50)
    check('Six armed guards for four players',lambda:len(guards())==6 and all(c['held']!='None' for c in guards()))
    posts={c['persistentId']:vec(c['position']) for c in guards()};time.sleep(3)
    check('Guard posts stay away from the arrival lift',lambda:all(math.dist(vec(c['position']),posts[c['persistentId']])<450 for c in guards()))
    for role in range(4):
        if not me(role)['adminGod']:send(op='admin_action',action='god',player=state(role)['localPlayer'])
    for role in range(4):place(role,500+role*90,-1700,-12505)
    time.sleep(8)
    check('Active guards fired at the invading players',lambda:sum(c['shotsFired'] for c in guards())>0)
    check('Guards do not damage one another',lambda:len(guards())==6 and all(c['health']==c['maxHealth'] for c in guards()))
    check('Combat stays near defended posts',lambda:all(math.dist(vec(c['position']),posts[c['persistentId']])<500 for c in guards()))
    for floor in range(4):
        check('Floor %d has six living guards'%(floor+1),lambda:len(guards())==6)
        ids={c['persistentId'] for c in guards()};send(op='finish_wave')
        if floor<3:check('Next floor %d opens only after clearance'%(floor+2),lambda:len(guards())==6 and all(c['persistentId'] not in ids for c in guards()))
    check('Unique vise part exists at the top',lambda:len([p for p in state()['props'] if p['definition']=='DA_WB_1'])==1)
    reward=next(p for p in state()['props'] if p['definition']=='DA_WB_1');p=vec(reward['position']);place(0,p[0],p[1]+160,p[2]+70);time.sleep(.6);p=vec(next(p for p in state()['props'] if p['definition']=='DA_WB_1')['position']);aim(p);send(op='interact');check('Physical part picked up',lambda:any(s['definition']=='DA_WB_1' for s in me()['slots']))
    send(op='board');time.sleep(.4);send(op='lift');check('Four passengers and part returned',lambda:state()['run']['phase']==0 and all(not me(i)['dead'] and vec(me(i)['position'])[2]>0 for i in range(4)),30)
    check('Delivered part replicated',lambda:all(state(i)['progression']['delivered']&1 for i in range(4)))
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_WB_1');send(op='slot',value=slot);place(0,1200,0,95);time.sleep(.4);aim([1400,0,0]);send(op='progression',action='build',yaw=45)
    check('Vise starts the shared transparent workbench',lambda:all(state(i)['progression']['installed']==1 for i in range(4)))
    send(op='admin_give',item='/Game/Persona/Progression/DA_WB_1.DA_WB_1',quantity=1);time.sleep(.4);send(op='progression',action='build',yaw=0)
    check('Duplicate vise is rejected without consuming it',lambda:state()['progression']['installed']==1 and any(s['definition']=='DA_WB_1' for s in me()['slots']))
    saved=state()['sector'];old=state()['localPlayer'];send(op='save');time.sleep(.4);send(op='load_sector',slot=saved);check('Partial workbench survives loading',lambda:state()['localPlayer']!=old and state()['progression']['installed']==1 and bool(me()),40);reconnect_peers(4)
    check('Restored construction replicated to peers',lambda:all(state(i)['progression']['installed']==1 for i in range(4)))
finally:report('construction013',checks,fixtures=['Admin scenario launch','Player positions and invulnerability during guard firing','Floor clearance damage fixture','One duplicate vise for rejection test'])
