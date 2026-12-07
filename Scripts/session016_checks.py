"""0.16 black-box UI helpers. Test resource/approach fixtures stay explicit."""
from session015_checks import *
def screenshot(name,r=0):
    src=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/('Artifacts/Previews/Player%d_game.png'%r);stamp=src.stat().st_mtime_ns if src.exists() else 0;send(r,op='shot');wait(lambda:src.exists() and src.stat().st_mtime_ns>stamp,20);out=ROOT/'Artifacts/Casino016';out.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out/(os.environ.get('PERSONA_REPORT_PREFIX','')+name+'.png'))
def owncard(r=0,index=0):
    actor=next(c['actor'] for c in state(r)['cardFaces'] if c['owner']==me(r)['persistentId'] and c['index']==index)
    return next(o for o in state(r)['tableObjects'] if o['actor']==actor)
def buttons(r=0):return [b for b in state(r)['casinoButtons'] if b['width']>0]
def reset():send(op='admin_action',action='casino_reset');time.sleep(.6)
def drive_hand(players,index=0,stop=None):
    for _ in range(160):
        if stop and stop():return
        if tab(index)['phase']==4:return
        for r in players:
            if me(r)['casinoTable']!=index:continue
            data=view(r)
            if state(r)['tableUI']['waiting'] or data['stage'] in ['Executing','Dealing','Revealing']:continue
            if data['turn']:
                if data['phase']==5:click('exchange',r)
                elif data['phase']==2:click('stand' if data['game']=='blackjack' else 'roll' if data['game']=='dice' else 'next' if data['game']=='russian' else 'call',r)
        time.sleep(.15)
    raise AssertionError('The UI hand did not settle')
