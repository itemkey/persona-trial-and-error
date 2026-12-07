"""Shared black-box transport for the opt-in Development diagnostics."""
import json,time,datetime,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIAG=Path(os.environ.get('PERSONA_DIAGNOSTICS',str(ROOT/'.work/Diagnostics')))

def read_snapshot(path):
    # The game atomically replaces snapshots. Windows' normal Python file open
    # denies delete sharing, which can stall Unreal's rename retry for 500 ms.
    # Share deletion so intensive sampling cannot hitch the simulation itself.
    if os.name!='nt':return path.read_bytes()
    import ctypes,msvcrt
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    create=kernel.CreateFileW
    create.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    create.restype=wintypes.HANDLE
    handle=create(str(path),0x80000000,7,None,3,0x80,None)
    if handle==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
    with os.fdopen(msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY),'rb') as stream:return stream.read()
def state(role=0):
    for attempt in range(40):
        try:
            data=json.loads(read_snapshot(DIAG/f'Player{role}.json'));break
        except (OSError,ValueError):
            if attempt==39:raise
            time.sleep(.005)
    if time.time()-datetime.datetime.fromisoformat(data['utc'].replace('Z','+00:00')).timestamp()>5:raise ValueError('Stale diagnostics')
    return data
def send(peer=0,**command):
    # Payloads may themselves contain a "role" (e.g. a physical casino piece).
    # Keep transport routing separate so such a packet reaches a real client.
    if not isinstance(peer,int) or not 0<=peer<=3:raise ValueError('Diagnostic peer must be 0..3')
    path=DIAG/f'Player{peer}.command';end=time.monotonic()+15
    while path.exists():
        if time.monotonic()>end:raise TimeoutError(str(path))
        time.sleep(.05)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(command),encoding='utf-8');tmp.replace(path)
def wait(test,seconds=30):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            if test():return
        except (OSError,ValueError,KeyError,IndexError,StopIteration):pass
        time.sleep(.15)
    raise AssertionError('Condition timed out')
def me(role=0):
    s=state(role)
    return next((c for c in s['characters'] if not c['npc'] and c['id']>=0 and c['id']==s['localPlayer']),{})

def peers_ready(count):
    host=state();ids={c['id'] for c in host['characters'] if not c['npc'] and not c['offline'] and c['id']>=0}
    return len(ids)==count and all(state(i)['localPlayer'] in ids and bool(me(i)) and state(i)['map']==host['map'] for i in range(count))

def reconnect_peers(count,port=None):
    if peers_ready(count):return
    for i in range(1,count):send(i,op='connect',address='127.0.0.1:'+str(port or os.environ.get('PERSONA_TEST_PORT','7788')))
    wait(lambda:peers_ready(count),45)
def held(role=0):
    s=state(role);return next(p for p in s['props'] if p['actor']==me(role)['held'])
def ammo(role=0):return sum(s['quantity'] for s in me(role)['slots'] if s['definition']=='DA_Ammo12GA')
def vec(text):return [float(text.split(a+'=')[1].split()[0]) for a in 'XYZ']
def place(role,x,y,z,yaw=0,pitch=0):send(0,op='place',player=state(role)['localPlayer'],x=x,y=y,z=z,yaw=yaw,pitch=pitch)

def approach_hub_terminal(role=0):
    """Place a diagnostic participant beside the current fixed terminal."""
    p=vec(next(h for h in state(role)['hub'] if h['kind']==6)['position'])
    place(role,p[0]-15,p[1]-110,p[2]+95)
def accept_trial(role=0):
    """Use the production acceptance RPC from within reach of the hub terminal."""
    place(role,-300,-393+role*100,-400,yaw=180,pitch=-15)
    time.sleep(.8)
    send(role,op='decision',accept=True)


def report(name,checks,**extra):
    phase_override=os.environ.get('PERSONA_VALIDATION_PHASE')
    if phase_override and name.startswith('phase') and '-' in name:
        name=phase_override+'-'+name.split('-',1)[1]
    if os.environ.get('PERSONA_PACKAGED')=='1' and name.startswith('phase') and '-packaged-' not in name:
        phase,suffix=name.split('-',1);name=phase+'-packaged-'+suffix
    name=os.environ.get('PERSONA_REPORT_PREFIX','')+name
    out=ROOT/'Artifacts/Validation';out.mkdir(parents=True,exist_ok=True)
    (out/(name+'.json')).write_text(json.dumps(dict(checks=checks,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),packaged=os.environ.get('PERSONA_PACKAGED')=='1',**extra),indent=2),encoding='utf-8')
