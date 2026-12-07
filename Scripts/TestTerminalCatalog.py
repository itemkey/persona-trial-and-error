"""Exercise the catalog through real terminal interaction and its UI callbacks.

Checks repeated row selection immediately and over subsequent layout frames,
filtering, empty results and the deferred trial at 1080p and 720p.
"""
import math,shutil
from phase4_checks import *
checks=[];OUT=ROOT/'.work/TerminalCatalog';OUT.mkdir(parents=True,exist_ok=True)
def check(name,predicate,seconds=10):
    wait(predicate,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def shot(name):
    p=ROOT/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime if p.exists() else 0
    send(op='shot');wait(lambda:p.exists() and p.stat().st_mtime>stamp,20);shutil.copy2(p,OUT/(name+'.png'))
def layout_valid():
    rows=state()['ui']['trialRows']
    selected=next((r for r in rows if r['id']==state()['ui']['selected']),None)
    return bool(selected) and selected['height']>=55 and selected['textHeight']<=selected['height']-19
def open_terminal():
    p=vec(next(h for h in state()['hub'] if h['id']=='HubTrialTerminal')['position']);place(0,p[0]-15,p[1]-110,95);time.sleep(.6)
    eye=vec(me()['camera']);d=[p[0]-eye[0],p[1]-33-eye[1],160-eye[2]]
    send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.3)
    shot('terminal_without_instruction')
    send(op='key',key='E',held=True);send(op='key',key='E',held=False)
    check('E opens freestanding terminal',lambda:state()['terminalOpen'])
try:
    check('Fresh diagnostic hub ready',lambda:bool(me()) and not me()['dead'] and state()['run']['phase']==0,60)
    open_terminal()
    for resolution in ['1920x1080','1280x720']:
        send(op='console',value='r.SetRes '+resolution+'w');time.sleep(1)
        send(op='ui_text',field='trial',text='');check(resolution+' shows all seven trials',lambda:len(state()['ui']['trialRows'])==7)
        check(resolution+' initial rows contain their text',layout_valid)
        baseline=[r['widget'] for r in state()['ui']['trialRows']]
        entries=[(r['id'],r['title']) for r in state()['ui']['trialRows']]
        for cycle in range(2):
            for identity,title in reversed(entries):
                send(op='ui_click',text=title);wait(lambda:state()['ui']['selected']==identity and layout_valid())
                # Cover the transient period that previously recreated every row.
                end=time.monotonic()+.45
                while time.monotonic()<end:
                    assert [r['widget'] for r in state()['ui']['trialRows']]==baseline,'Selection recreated catalog rows'
                    assert layout_valid(),'Row text overflows or rows overlap after selection'
                    time.sleep(.04)
        checks.append(dict(check=resolution+' repeated selection preserves rows and selected label bounds',passed=True));print('PASS',checks[-1]['check'],flush=True)
        shot('catalog_'+resolution)
        send(op='ui_text',field='trial',text='верстак');check(resolution+' workbench search finds exactly three sources',lambda:set(state()['ui']['trials'])=={'Construction','Casino','WorkbenchLater'})
        check(resolution+' filtered rows remain valid',layout_valid);shot('search_'+resolution)
        send(op='ui_click',text='Третье испытание — позже');check(resolution+' deferred trial cannot be accepted',lambda:state()['ui']['selected']=='WorkbenchLater' and not state()['ui']['acceptEnabled'])
        send(op='ui_text',field='trial',text='zz_nonexistent_item');check(resolution+' empty search clears results and disables acceptance',lambda:not state()['ui']['trials'] and state()['ui']['icons']==0 and not state()['ui']['acceptEnabled'])
        send(op='ui_click',text='Предмет: Верстак');check(resolution+' workbench shortcut restores filtered results',lambda:len(state()['ui']['trials'])==3)
    send(op='ui_text',field='trial',text='деньги');check('Money search includes the bank',lambda:'Bank' in state()['ui']['trials'])
    send(op='ui_text',field='trial',text='динамит');check('Dynamite search includes the train',lambda:'TrainHeist' in state()['ui']['trials'])
    send(op='ui_text',field='trial',text='Shooting');check('Trial name search selects Shooting',lambda:state()['ui']['trials']==['Shooting'] and state()['ui']['selected']=='Shooting')
    send(op='ui_click',text='Закрыть · Tab / Esc');check('Catalog closes normally',lambda:not state()['terminalOpen'])
finally:report('terminal-catalog',checks)
