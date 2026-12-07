"""Local packaged QA. Spawn, placement and door controls use diagnostic fixtures."""
import os,sys,subprocess,time,math,shutil,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
archive=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'Artifacts'/'SedanPlaytest'
run=next(p for p in (archive,archive/'Windows') if (p/'PersonaTrial/Binaries/Win64/PersonaTrial.exe').is_file())
exe=run/'PersonaTrial/Binaries/Win64/PersonaTrial.exe'
envroot=run/'PersonaTrial'
os.environ['PERSONA_DIAGNOSTICS']=str(envroot/'.work/Diagnostics')
sys.path.insert(0,str(root/'Scripts'))
from phase4_checks import state,send,wait,vec,place,peers_ready
processes=[]
logs=root/'.work/SedanQA'
logs.mkdir(exist_ok=True)
(envroot/'Artifacts/Previews').mkdir(parents=True,exist_ok=True)
(root/'Artifacts/Previews').mkdir(parents=True,exist_ok=True)
port=7896
stamp=str(int(time.time()))
checks=[]
def verify(test,predicate,timeout=15):
    wait(predicate,timeout)
    checks.append(test)
    print('PASS',test,flush=True)
def join(role):
    log=logs/f'p{role}-{stamp}.log'
    args=[str(exe),'/Game/Persona/Maps/L_Hub?listen' if role==0 else f'127.0.0.1:{port}',
          '-CustomConfig=Local','-nosteam','-unattended','-windowed','-ResX=1280','-ResY=720','-ForceRes',
          f'-port={port}', f'-PersonaProfile=SedanQA{stamp}P{role}',f'-PersonaDiagnostics=Player{role}',
          '-RenderOffscreen' if role==0 else '-nullrhi','-nosound',f'-abslog={log}',f'-UserDir={logs}/Profiles/{stamp}/{role}']
    processes.append(subprocess.Popen(args,cwd=str(run),creationflags=subprocess.CREATE_NO_WINDOW))
def record_stance():
    import csv
    with (logs/'stance.csv').open('w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['utc','x','y','z','vx','vy','vz','pitchyawroll','contacts','spring','seats'])
        prev=''
        while True:
            try:
                snap=state()
                if snap['utc']!=prev and snap['vehicles']:
                    v=snap['vehicles'][0]
                    writer.writerow([snap['utc'],*vec(v['position']),*vec(v['velocity']),v['rotation'],[w['contact'] for w in v['wheels']],[int(w['spring']) for w in v['wheels']],v['seats']]);out.flush()
                    prev=snap['utc']
            except (ValueError, KeyError, OSError):pass
            time.sleep(.10)
import threading
threading.Thread(target=record_stance,daemon=True).start()
def current():
    return next(v for v in state()['vehicles'] if v['id']==identity)
def player(role):
    return next(v['actor'] for v in state()['characters'] if not v['npc'] and v['id']==state(role)['localPlayer'])
def seat(role):
    p=vec(current()['position'])
    side=1 if role%2 else -1
    yaw=-90 if side>0 else 90
    place(role,p[0]+380,p[1]+side*280,95,yaw=yaw)
    time.sleep(.5)
    place(role,p[0]+(40 if role<2 else -65),p[1]+side*178,95,yaw=yaw,pitch=-32)
    time.sleep(.65)
    tap('E',role)
    verify(f'Seat {role+1} entered with E and replicated',lambda:current()['seats'][role]==player(role) and next(v for v in state(role)['vehicles'] if v['id']==identity)['seats'][role]!='None')
def tap(k,r=0):
    send(r,op='key',key=k,held=True);time.sleep(.20);send(r,op='key',key=k,held=False)
def joints(label):
    fields=['actor','animation','position','armL','armR','lowerarm_l','lowerarm_r','hand_l','hand_r']
    rows=[{k:c.get(k) for k in fields} for c in state()['characters'] if not c['npc']]
    (logs/(label+'.json')).write_text(json.dumps(rows,indent=2))
    occupants=set(current()['seats'][1:])
    points={(c['actor'],k):vec(c[k]) for c in rows if c['actor'] in occupants
            for k in ('lowerarm_l','lowerarm_r','hand_l','hand_r')}
    # Door skins are about 90 cm from the centre. Allow clearance for limb thickness.
    if len(points)!=12 or any(abs(p[1])>70 for p in points.values()):
        raise AssertionError(f'Passenger arm clearance ({label}): {points}')
    return points
def image(name):
    src=envroot/'Artifacts/Previews/Player0_game.png';t=src.stat().st_mtime_ns if src.exists() else 0
    send(op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>t,25);time.sleep(.24)
    shutil.copy2(src,root/'Artifacts/Previews'/('Persona-Sedan-'+name+'.png'))
try:
    join(0);verify('Solo hub is ready',lambda:peers_ready(1),100)
    place(0,-2675,1550,95);time.sleep(.5)
    before={v['id'] for v in state()['vehicles']}
    send(op='admin_action',action='spawn_car')
    verify('Production sedan spawns from host test panel',lambda:any(v['id'] not in before for v in state()['vehicles']))
    identity=next(v['id'] for v in state()['vehicles'] if v['id'] not in before)
    verify('Four wheels on level floor',lambda:len(current()['wheels'])==4 and all(w['contact'] for w in current()['wheels']))
    def correct_wheelbase():
        contacts=[vec(w['at']) for w in current()['wheels']]
        # Chaos reports front left/right, then rear left/right. Measure both sides.
        return all(abs(math.dist(contacts[i],contacts[i+2])-300)<2 for i in (0,1))
    verify('Both physical axles align with the 3 m wheelbase', correct_wheelbase)
    p=vec(current()['position'])
    place(0,p[0]+247,p[1]-332,95,127,-10)
    time.sleep(1.75);image('Game')
    seat(0);time.sleep(1);image('Cabin')
    tap('SpaceBar');verify('Parking brake releases from the driver seat',lambda:not current()['handbrake'])
    tap('SpaceBar');verify('Parking brake sets again',lambda:current()['handbrake'])
    join(1);verify('Two-player listen session',lambda:peers_ready(2),65);seat(1)
    tap('SpaceBar',1);time.sleep(.5)
    verify('Passenger Space keeps parking brake and seat',lambda:current()['handbrake'] and current()['seats'][1]==player(1))
    join(2);join(3);verify('Four-player listen session',lambda:peers_ready(4),80);seat(2);seat(3)
    verify('Four seats occupied with passenger mass',lambda:all(x!='None' for x in current()['seats']) and abs(current()['mass']-1420)<4)
    for k in ('N','F'):tap(k)
    verify('Starter runs',lambda:current()['engine'])
    send(op='key',key='LeftShift',held=True);time.sleep(.3);tap('One');send(op='key',key='W',held=True);time.sleep(.7);tap('SpaceBar');send(op='key',key='LeftShift',held=False)
    verify('Car moves in first with all seats occupied',lambda:current()['gear']==1 and math.dist(vec(current()['velocity']),[0,0,0])>125,10)
    moving=joints('driving')
    image('Moving')
    rolling=joints('rolling')
    send(op='key',key='W',held=False);send(op='key',key='S',held=True)
    verify('Car brakes to a stop',lambda:math.dist(vec(current()['velocity']),[0,0,0])<35,15)
    tap('SpaceBar');send(op='key',key='S',held=False)
    for move in ['door','trunk']:
        send(op='vehicle',id=identity,action='control',move=move,value=0)
    for i in range(4):
        tap('E',i)
        verify(f'Player {i+1} exits',lambda:current()['seats'][i]=='None')
        if i==0:
            x,y,z=vec(current()['position'])
            place(0,x-345,y-420,z+93,51,-10)
            time.sleep(1.0)
            image('Open')
            parked=joints('parked')
            verify('Passenger wrists and elbows stay inside and within 2 cm in car space',
                   lambda:all(math.dist(moving[k],sample[k])<2 for k in moving for sample in (rolling,parked)))
            place(0,x-60,y-380,z+93,90,-12)
            time.sleep(.8)
            image('Side')
    print('SEDAN_PLAYTEST_PASS', flush=True)
finally:
    for proc in reversed(processes):
        if proc.poll() is None:proc.terminate()
    for proc in processes:proc.wait(timeout=20)
    (logs/'checks.json').write_text(json.dumps(checks,indent=2))
