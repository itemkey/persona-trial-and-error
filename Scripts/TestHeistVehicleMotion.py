"""Steering and save/restart while the authoritative car is moving."""
import math,shutil
from phase4_checks import *
checks=[];completed=False
def check(n,p,t=15):wait(p,t);checks.append(dict(check=n,passed=True));print('PASS',n,flush=True)
def key(k,v):send(op='key',key=k,held=v);time.sleep(.18)
def tap(k):key(k,True);key(k,False)
def car():return next(v for v in state()['vehicles'] if v['id']==identity)
def speed():return math.sqrt(sum(x*x for x in vec(car()['velocity'])))
try:
 check('Solo diagnostic host is ready',lambda:peers_ready(1),35)
 identity=next(v['id'] for v in state()['vehicles'] if v['owned']);count=len(state()['vehicles']);cargo=car()['cargo']
 place(0,0,-1000,95);time.sleep(.3);send(op='vehicle',id=identity,action='place',x=-1600,y=0,z=50,yaw=0)
 check('Car settles on the hub floor',lambda:math.hypot(vec(car()['position'])[0]+1600,vec(car()['position'])[1])<40 and speed()<25 and all(w['contact'] for w in car()['wheels']))
 p=vec(car()['position']);place(0,p[0]+30,p[1]-210,p[2]+95);time.sleep(.4);send(op='vehicle',id=identity,action='seat',actor=me()['actor'],seat=0);check('Driver seated',lambda:car()['seats'][0]==me()['actor'])
 tap('N')
 if not car()['engine']:tap('F')
 key('LeftShift',True);tap('One');key('W',True);time.sleep(.5);key('LeftShift',False)
 if car()['handbrake']:tap('SpaceBar')
 check('Car moves before saving',lambda:speed()>250,8)
 key('D',True);check('Steering turns the moving chassis',lambda:abs(float(car()['rotation'].split('Y=')[1].split()[0]))>12,5);key('D',False)
 image=ROOT/'Artifacts/Previews/Player0_game.png';stamp=image.stat().st_mtime if image.exists() else 0;send(op='shot');wait(lambda:image.exists() and image.stat().st_mtime>stamp,20);shutil.copy2(image,ROOT/'.work/HeistQA/game_driver.png')
 p=vec(car()['position']);slot=state()['sector'];old=state()['localPlayer'];send(op='save');time.sleep(.3);key('W',False);send(op='load_sector',slot=slot)
 check('Driving seat, manual gear and car identity restore once',lambda:state()['localPlayer']!=old and bool(me()) and len(state()['vehicles'])==count and car()['seats'][0]==me()['actor'] and car()['gear']==1,35)
 check('Motion resumes near the saved location',lambda:math.dist(vec(car()['position']),p)<600 and car()['physics'] and all(w['contact'] for w in car()['wheels']))
 check('Cargo survives an in-motion save unchanged',lambda:car()['cargo']==cargo)
 key('S',True);wait(lambda:speed()<30,10);key('S',False);send(op='vehicle',id=identity,action='control',move='exit',value=0)
 check('Driver can exit after restoring motion',lambda:car()['seats'][0]=='None')
 completed=True
finally:
 for k in ['W','S','D','LeftShift']:send(op='key',key=k,held=False)
 report('heist-vehicle-motion',checks,completed=completed,fixtures='Participant/car starting position only; production keyboard steering, physics and save/reload')
