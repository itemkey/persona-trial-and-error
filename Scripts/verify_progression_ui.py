"""Render the installed stage and open the dealer through the actual E trace."""
import math,shutil
from phase4_checks import *
def aim(point):
    eye=vec(me()['camera']);d=[point[i]-eye[i] for i in range(3)];send(op='look',yaw=math.degrees(math.atan2(d[1],d[0])),pitch=math.degrees(math.atan2(d[2],math.hypot(*d[:2]))));time.sleep(.3)
def shot(name):
    p=ROOT/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime if p.exists() else 0;send(op='shot');wait(lambda:p.exists() and p.stat().st_mtime>stamp,25);shutil.copy2(p,ROOT/'.work/ProgressionQA'/('game_'+name+'.png'))
pos=vec(state()['progression']['position']);place(0,pos[0],pos[1]-370,95);time.sleep(.5);aim([pos[0],pos[1],100]);shot('workbench')
approach_hub_terminal();time.sleep(.3);send(op='decision',accept=True,trialId='Casino');wait(lambda:state()['run']['loaded'] and state()['run']['phase']==1,40)
send(op='board');time.sleep(.3);send(op='lift');wait(lambda:state()['run']['lift']==2,25)
place(0,0,-490,-12508);time.sleep(.5);aim([0,-690,-12500]);send(op='interact');time.sleep(.6);shot('casino')
send(op='ui_click',text='Закрыть · Esc');send(op='board');time.sleep(.3);send(op='lift');wait(lambda:state()['run']['phase']==0,25)
print('PROGRESSION_GAME_UI_OK')
