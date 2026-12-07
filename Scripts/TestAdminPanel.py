"""Exercise the real admin UI and host RPC boundary in a disposable two-player sector."""
import shutil
from phase4_checks import *
checks=[];completed=False
OUT=ROOT/('.work/AdminPanelPackaged' if os.environ.get('PERSONA_PACKAGED')=='1' else '.work/AdminPanel');OUT.mkdir(parents=True,exist_ok=True)
def check(name,pred,seconds=15):
 wait(pred,seconds);checks.append(dict(check=name,passed=True));print('PASS',name,flush=True)
def click(text):send(op='ui_click',text=text);time.sleep(.35)
def admin(action,argument='',value=0,player=-1,role=0):send(role,op='admin_action',action=action,argument=argument,value=value,player=player);time.sleep(.35)
def key(name='Tilde',**kw):send(op='key',key=name,ui=True,**kw);time.sleep(.25)
def select(field,identity):send(op='admin_select',field=field,id=identity);time.sleep(.3)
def money(role=0):return sum(x['quantity'] for x in me(role)['slots'] if x['definition']=='DA_Banknote')
def shot(name):
 p=Path(os.environ.get('PERSONA_GAME_ROOT',str(ROOT)))/'Artifacts/Previews/Player0_game.png';stamp=p.stat().st_mtime if p.exists() else 0;send(op='shot');wait(lambda:p.exists() and p.stat().st_mtime>stamp,20);shutil.copy2(p,OUT/(name+'.png'))
def abort():
 click('Испытания');click('Прервать испытание и вернуть группу БЕЗ ДОБЫЧИ');click('Прервать испытание и вернуть группу БЕЗ ДОБЫЧИ');check('Admin abort returns group without extracting rewards',lambda:state()['run']['phase']==0 and state()['run']['lift']==0,25)
def start(trial):
 click('Испытания');select('trial',trial);click('Запустить выбранное испытание и отправить группу');check(trial+' admin launch loads and carries both players',lambda:state()['run']['trialId']==trial and state()['run']['lift']==2 and all(not me(i)['transit'] for i in range(2)),65)
try:
 wait(lambda:bool(me()),90)
 send(op='console',value='open /Game/Persona/Maps/L_MainMenu');wait(lambda:state()['map']=='L_MainMenu',30)
 send(op='menu',action='new');wait(lambda:bool(me()) and bool(state()['sector']),40);reconnect_peers(2)
 check('Two-player disposable hub ready',lambda:peers_ready(2) and state()['run']['phase']==0,60)
 key(code=192,character=96);check('English physical grave opens panel',lambda:state()['panelOpen'])
 key(held=True,repeat=True,code=192,character=96);check('Held-key repeat does not toggle panel',lambda:state()['panelOpen']);key(held=False,code=192)
 check('Six admin pages and six available trials',lambda:state()['ui']['adminPages']==6 and state()['ui']['adminTrials']==6)
 for n,label in enumerate(['Игроки','Предметы','Испытания','Машины','Сценарии','Сервер']):
  click(label);check('Page '+label+' opens',lambda n=n:state()['ui']['adminPage']==n)
 click('Предметы');send(op='ui_text',field='item',text='купюр');time.sleep(.4);key('None',character=1105)
 check('Russian ё closes panel while search has focus',lambda:not state()['panelOpen'])
 key('None',character=1025);check('Russian Ё opens panel',lambda:state()['panelOpen'])
 key('Escape');check('Escape restores gameplay',lambda:not state()['panelOpen'] and not state()['pauseOpen'])
 key('F10');check('F10 fallback opens panel',lambda:state()['panelOpen'])
 for res in ['1920x1080','1280x720']:
  send(op='console',value='r.SetRes '+res+'w');time.sleep(1);shot('admin_'+res)
  check(res+' admin frame has bounded geometry',lambda:bool(state()['ui']['adminFrameSize']) and '0.000'!=state()['ui']['adminFrameSize'])
 click('Предметы');before=money();click('Выдать 1000 купюр для теста казино');check('UI grants 1000 banknotes without a special give fixture',lambda:money()==before+1000)
 check('Sector records admin usage',lambda:state()['adminUsed'])
 before_remote=money(1);admin('give','/Game/Persona/Progression/DA_Banknote.DA_Banknote',100,role=1);time.sleep(.7)
 check('Remote client cannot invoke admin give',lambda:money(1)==before_remote)
 other=state(1)['localPlayer'];select('player',other);click('Выдать 1 динамит для теста банка');check('Host can grant a chosen remote player dynamite',lambda:any(s['definition']=='DA_Dynamite' for s in me(1)['slots']))
 select('player',-1);click('Игроки');click('Восстановить здоровье, силы, еду и воду / оживить');check('Heal restores health and water',lambda:me()['health']>=99 and me()['water']>=99)
 click('Бессмертие: включить / выключить');health=me()['health'];click('Получить 25 урона');check('God mode rejects real damage',lambda:me()['adminGod'] and me()['health']==health)
 click('Бессмертие: включить / выключить');click('Получить 25 урона');check('Normal damage resumes after god mode',lambda:not me()['adminGod'] and me()['health']<health)
 click('Восстановить здоровье, силы, еду и воду / оживить');click('Заморозить / восстановить расход сил, еды и воды');check('Vitals freeze enabled',lambda:me()['adminVitals'])
 click('Полёт сквозь стены: включить / выключить · WASD, Space / Ctrl');check('Noclip flying enabled',lambda:me()['adminFly']);click('Полёт сквозь стены: включить / выключить · WASD, Space / Ctrl');check('Noclip flying disabled safely',lambda:not me()['adminFly'])
 click('Машины');click('Создать запертую машину для теста взлома');check('UI spawns a physical owned car',lambda:len(state()['vehicles'])==1 and state()['vehicles'][0]['owned'] and state()['vehicles'][0]['locked'])
 car=state()['vehicles'][0]['id'];select('car',car);click('Отпереть машину и завершить взлом');check('Car unlock works',lambda:not state()['vehicles'][0]['locked'])
 click('Восстановить вертикальное положение и остановить');check('Car reset keeps its permanent ID and handbrake',lambda:state()['vehicles'][0]['id']==car and state()['vehicles'][0]['handbrake'])
 click('Удалить пустую машину (повторное нажатие)');check('First delete click requests confirmation',lambda:len(state()['vehicles'])==1);click('Удалить пустую машину (повторное нажатие)');check('Confirmed empty-car deletion',lambda:not state()['vehicles'])
 admin('god');admin('god',player=other)
 start('Bank');click('Сценарии');click('Банк: изучить камеры, тревогу и слабого кассира');check('Admin bank recon is shared',lambda:all(state(i)['heist']['recon']==7 for i in range(2)))
 click('Банк: поднять тревогу');check('Bank alarm starts',lambda:state()['heist']['alarm'])
 click('Банк: открыть хранилище сотрудником');click('Банк: открыть хранилище сотрудником');check('Repeated open creates exactly 20 cash bundles',lambda:len([p for p in state()['props'] if p['definition']=='DA_Banknote' and p['quantity']==100])==20)
 click('Банк / поезд: остановить / продолжить таймер');t=state()['heist']['elapsed'];time.sleep(1);check('Heist clock pauses',lambda:abs(state()['heist']['elapsed']-t)<.25)
 click('Банк / поезд: остановить / продолжить таймер');check('Heist clock resumes',lambda:state()['heist']['elapsed']>t+.3)
 abort();start('TrainHeist');click('Сценарии');click('Поезд: остановить состав у переезда');check('Admin stops train and creates its driver',lambda:state()['heist']['stopped'] and any(c['npc'] and '_heist_Driver' in c.get('persistentId','') for c in state()['characters']))
 click('Поезд: показать номер ящика с динамитом');check('Host-only hint reports a numbered crate',lambda:'ящик ' in state()['ui']['adminResult']);shot('train_admin')
 abort();click('Сервер');click('Сохранить текущий сектор');slot=state()['sector'];send(op='load_sector',slot=slot);check('Admin-marked sector reloads',lambda:state()['sector']==slot and state()['adminUsed'] and bool(me()),45)
 check('God and flying do not persist across reload',lambda:not me()['adminGod'] and not me()['adminFly'] and not me()['adminVitals'])
 completed=True
finally:report(os.environ.get('PERSONA_ADMIN_REPORT','admin-panel'),checks,completed=completed)
