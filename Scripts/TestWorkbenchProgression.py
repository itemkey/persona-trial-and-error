"""Opt-in production RPC checks on the fresh four-peer diagnostic hub."""
import math,shutil
from phase4_checks import *
checks=[]
def check(name,predicate,seconds=15):
    wait(predicate,seconds);checks.append({'check':name,'passed':True});print('PASS',name,flush=True)
def aim(role,point):
    eye=vec(me(role)['camera']);d=[point[i]-eye[i] for i in range(3)]
    send(role,op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))))
def snap(name):
    if not os.environ.get('PERSONA_RENDER_VERIFY'):return
    path=ROOT/'Artifacts/Previews/Player0_game.png';stamp=path.stat().st_mtime if path.exists() else 0
    send(op='shot');wait(lambda:path.exists() and path.stat().st_mtime>stamp,25)
    out=ROOT/'.work/ProgressionQA';out.mkdir(parents=True,exist_ok=True);shutil.copy2(path,out/('game_'+name+'.png'))
def start(trial):
    approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId=trial)
    check(trial+' accepted',lambda:state()['run']['phase']==1 and state()['run']['loaded'],30)
    send(op='board');time.sleep(.4);send(op='lift')
    check(trial+' four passengers',lambda:state()['run']['passengers']==4)
    check(trial+' arrival',lambda:state()['run']['lift']==2,25)
def move(action,value=0,role=0):
    p=state()['progression'];send(role,op='progression',action='casino',round=p['round'],step=p['step'],move=action,value=value);time.sleep(.3)
try:
    if not os.environ.get('PERSONA_PROGRESSION_RESUME'):
        check('Fresh hub contains terminal, lift and travel controls',lambda:set(h['id'] for h in state()['hub'])=={'ProgressionLift','HubTrialTerminal','HubControl_depart','HubControl_return'})
        check('Four peers connected',lambda:len([c for c in state()['characters'] if not c['npc']])==4)
        send(op='terminal');send(op='ui_click',text='Предмет: Верстак')
        check('Workbench search lists exactly three trials',lambda:set(state()['ui']['trials'])=={'Construction','Casino','WorkbenchLater'})
        send(op='key',key='Escape',held=True);send(op='key',key='Escape',held=False)
        start('Construction')
        for floor in range(4):
            check('Floor '+str(floor+1)+' has six armed guards',lambda:len([c for c in state()['characters'] if c['npc'] and not c['dead']])==6)
            ids={c['actor'] for c in state()['characters'] if c['npc'] and not c['dead']}
            send(op='finish_wave')
            if floor<3:check('Next floor guards spawned',lambda:any(c['npc'] and not c['dead'] and c['actor'] not in ids for c in state()['characters']))
        check('Unique construction reward spawned',lambda:any(p['definition']=='DA_WB_1' for p in state()['props']))
        reward=next(p for p in state()['props'] if p['definition']=='DA_WB_1');at=vec(reward['position'])
        place(0,at[0],at[1]+160,at[2]+70);time.sleep(.4);wait(lambda:abs(vec(me()['velocity'])[2])<1,5);at=vec(next(p for p in state()['props'] if p['definition']=='DA_WB_1')['position']);aim(0,at);send(op='interact')
        check('Reward picked up',lambda:any(s['definition']=='DA_WB_1' for s in me()['slots']))
    send(op='board');time.sleep(.3);send(op='lift');check('Return to hub',lambda:state()['run']['phase']==0,25);check('All passengers physically in hub',lambda:all(vec(c['position'])[2]>0 and not c['dead'] for c in state()['characters'] if not c['npc']))
    check('Delivery replicated to all peers',lambda:all(state(i)['progression']['delivered']==1 for i in range(4)))
    slot=next(i for i,s in enumerate(me()['slots']) if s['definition']=='DA_WB_1');send(op='slot',value=slot)
    place(0,1200,0,95);time.sleep(.4);aim(0,[1400,0,0]);send(op='progression',action='build',yaw=45)
    check('First part installed',lambda:all(state(i)['progression']['installed']==1 for i in range(4)))
    send(op='save');time.sleep(.5);check('Save format and write',lambda:state()['saveVersion']==9 and not state()['saveError'])
    snap('workbench')
    start('Casino')
    place(0,0,-490,-12508);time.sleep(.5);send(op='progression',action='open');time.sleep(.3)
    snap('casino')
    before=state()['progression']['round'];move('start',3)
    check('No money blocks bets',lambda:state()['progression']['round']==before)
    send(op='admin_give',item='/Game/Persona/Progression/DA_Banknote.DA_Banknote',quantity=500)
    check('Diagnostic money fixture',lambda:any(s['definition']=='DA_Banknote' for s in me()['slots']))
    move('start',3);check('Dice round starts',lambda:not state()['progression']['done'])
    send(op='progression',action='fixture',result=7);move('next');check('Dice win recorded',lambda:state()['progression']['wins']&4)
    move('start',5);send(op='progression',action='fixture',result=7);move('spin',7);check('Roulette win recorded',lambda:state()['progression']['wins']&16)
    move('start',0);move('exchange',0);check('Draw poker resolves',lambda:state()['progression']['done'])
    move('start',1)
    for _ in range(4):move('call')
    check('Holdem resolves',lambda:state()['progression']['done'])
    move('start',2);move('stand');check('Blackjack resolves',lambda:state()['progression']['done'])
    move('start',4);send(op='progression',action='fixture',danger=1);move('next');check('Russian roulette victory',lambda:state()['progression']['wins']&8)
    send(op='progression',action='fixture',wins=23);move('start',4);send(op='progression',action='fixture',danger=1);move('next')
    check('Final winner receives casino part',lambda:any(s['definition']=='DA_WB_2' for s in me()['slots']))
    check('Casino part not delivered on pickup',lambda:state()['progression']['delivered']==1)
    send(op='ui_click',text='Закрыть · Esc');send(op='board');time.sleep(.3);send(op='lift');check('Casino extraction',lambda:state()['run']['phase']==0,25)
    check('Casino delivery is physical',lambda:state()['progression']['delivered']==3)
finally:
    report('workbench-progression',checks)
