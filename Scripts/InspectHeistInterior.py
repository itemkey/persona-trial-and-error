"""Focused live render check: empty hands, lamp state and unlit comparison."""
import math,shutil
from phase4_checks import *
wait(lambda:peers_ready(2),60);approach_hub_terminal();time.sleep(.4);send(op='decision',accept=True,trialId='TrainHeist');wait(lambda:all(state(i)['run']['loaded'] for i in range(2)),35);send(op='board');time.sleep(.4);send(op='lift');wait(lambda:state()['run']['lift']==2,25)
v=next(v for v in state()['vehicles'] if not v['owned']);identity=v['id'];p=vec(v['position']);place(0,p[0]+170,p[1],-12505);time.sleep(.4);send(op='vehicle',id=identity,action='panel');time.sleep(.4)
while next(v for v in state()['vehicles'] if v['id']==identity)['locked']:
 v=next(v for v in state()['vehicles'] if v['id']==identity);send(op='progression',action='casino',round='vehicle:'+identity,step=v['hackPhase']*16+v['hackStep'],move='hack',value=v['hackSequence'][v['hackPhase']*3+v['hackStep']]);time.sleep(.25)
send(op='ui_click',text='Закрыть · Esc');send(op='vehicle',id=identity,action='place',x=36000,y=-46000,z=-12540,yaw=-90);time.sleep(.5);send(op='heist_fixture',elapsed=173);wait(lambda:state()['heist']['stopped'],12)
for c in state()['characters']:
 if c['npc']:send(op='ai_pause',actor=c['actor'],paused=True)
place(0,31600,-46000,-12385,yaw=180);time.sleep(.8)
print({k:me().get(k) for k in ['position','camera','armsVisible','armsBounds','held','transit']},flush=True)
for command in ['getall PointLightComponent Intensity','getall PointLightComponent RelativeLocation','getall PointLightComponent bVisible']:
 send(op='console',value=command)
def shot(n):
 p=ROOT/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime;send(op='shot');wait(lambda:p.stat().st_mtime>stamp,20);shutil.copy2(p,ROOT/'.work/HeistQA'/n)
shot('interior_empty_lit.png');send(op='console',value='viewmode unlit');time.sleep(.5);shot('interior_empty_unlit.png');send(op='console',value='viewmode lit')
