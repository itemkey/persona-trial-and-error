"""Play the lock UI through keys and visible resistance, never read its secret angle."""
import math,shutil
from phase4_checks import *
def key(k,v):send(op='key',key=k,held=v)
def close():key('Escape',True);time.sleep(.12);key('Escape',False)
def set_angle(goal):
    current=state()['lock']['angle'];direction='D' if goal>current else 'A';key(direction,True)
    wait(lambda:'lock' not in state() or state()['lock']['phase']>0 or (state()['lock']['angle']>=goal-1 if direction=='D' else state()['lock']['angle']<=goal+1),4)
    key(direction,False);time.sleep(.13)
def play_lock(identity,save_once=False):
    def car():return next(v for v in state()['vehicles'] if v['id']==identity)
    send(op='vehicle',id=identity,action='panel');wait(lambda:'lock' in state(),5)
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';send(op='shot');time.sleep(.5)
    if src.exists():shutil.copy2(src,ROOT/'Artifacts/Overhaul013/lock_interface.png')
    probes=[]
    try:
        # A sweep uses the real pick angle, tension, resistance and recoil.
        for angle in range(-70,71,14):
            if car()['hackPhase']>0:break
            set_angle(angle);key('LeftMouseButton',True);end=time.monotonic()+1.0;peak=0
            while time.monotonic()<end:
                if car()['hackPhase']>0:break
                peak=max(peak,state().get('lock',{}).get('turn',0));time.sleep(.04)
            key('LeftMouseButton',False);probes.append([angle,peak]);time.sleep(.34)
        wait(lambda:car()['hackPhase']==1 or not car()['locked'],3)
        if save_once:
            close();slot=state()['sector'];old=state()['localPlayer'];send(op='save');time.sleep(.3);send(op='load_sector',slot=slot);wait(lambda:state()['localPlayer']!=old and bool(me()) and any(v['id']==identity for v in state()['vehicles']),40)
            count=len([c for c in state()['characters'] if not c['npc']]);reconnect_peers(count)
            assert car()['hackPhase']==1 and car()['locked'],'Lock phase reset after loading'
            send(op='vehicle',id=identity,action='panel');wait(lambda:'lock' in state(),5)
        for _ in range(24):
            if not car()['locked']:break
            key('SpaceBar',True);time.sleep(.07);key('SpaceBar',False);time.sleep(.09)
        wait(lambda:not car()['locked'],5)
        return probes
    finally:
        for k in ['A','D','LeftMouseButton','SpaceBar']:key(k,False)
