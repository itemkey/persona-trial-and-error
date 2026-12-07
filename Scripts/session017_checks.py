"""Actual-input acceptance, with explicit resource/approach fixtures."""
from session016_checks import *
def screenshot(name,r=0):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/('Artifacts/Previews/Player%d_game.png'%r);stamp=src.stat().st_mtime_ns if src.exists() else 0;send(r,op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,20);out=ROOT/'Artifacts/Casino017';out.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out/(os.environ.get('PERSONA_REPORT_PREFIX','')+name+'.png'))
def drive_hand(players,index=0,stop=None):
    deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        if stop and stop():return
        if tab(index)['phase']==4:return
        for r in players:
            if me(r)['casinoTable']!=index:continue
            data=view(r)
            if state(r)['tableUI']['waiting'] or data['stage'] in ['Executing','Dealing','Revealing']:continue
            if data['turn']:
                if data['phase']==5:click('exchange',r)
                elif data['phase']==2:click('stand' if data['game']=='blackjack' else 'roll' if data['game']=='dice' else 'call',r)
        time.sleep(.15)
    raise AssertionError('The UI hand did not settle within 120s')
def clear(r=0):send(op='admin_action',action='clear_inventory',player=state(r)['localPlayer']);time.sleep(.25)
def cursor_synthesis(n,enabled):
    for r in range(n):send(r,op='console',value='Slate.EnableSyntheticCursorMoves '+str(int(enabled)))
def hover_piece(role,r=0,index=0,seat=None):
    def find():return next(o for o in state(r)['tableObjects'] if o['role']==role and o['table']==index and (seat is None or o['seat']==seat))
    at=visible_target(find);mouse(at,'move',r=r);return at
def leave_all(n,index):
    for r in range(n):
        if me(r)['casinoTable']==index:click('leave',r);wait(lambda r=r:me(r)['casinoTable']==-1)
def target(name,index=0,r=0):return next(t for t in state(r)['tableTargets'] if t['name']==name and t['table']==index and t['seat']==me(r)['casinoSeat'])
def xy(s):return [float(s.split(k+'=')[1].split()[0]) for k in ['X','Y']]
