"""Save subtle procedural table foley in the canonical master before export."""
import sys,math,random,wave,struct,hashlib,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from persona_paths import MASTER,require_master,organize_master
require_master();s=bpy.context.scene
if not s.get('casino015_audio'):
    stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();backup=MASTER.parent/'Backups'/('persona_before_table_audio_'+time.strftime('%Y%m%d_%H%M%S')+'.blend');shutil.copy2(MASTER,backup)
    folder=MASTER.parent/'Assets/TableFoley015';folder.mkdir(parents=True,exist_ok=True)
    for kind,duration in [('Card',.23),('Chips',.27),('Cloth',.32)]:
        rng=random.Random(kind);rate=24000;values=[];smooth=0
        for i in range(round(duration*rate)):
            t=i/rate;noise=rng.uniform(-1,1);smooth=.85*smooth+.15*noise
            if kind=='Chips':v=sum(math.sin(math.tau*f*t)*math.exp(-t*k) for f,k in [(1800,45),(2900,65),(4100,85)])*.09+noise*math.exp(-t*110)*.15
            elif kind=='Card':v=(noise-smooth)*.09*(math.sin(math.pi*t/duration)**1.5)*(1+.4*math.sin(150*t))+noise*.12*math.exp(-t*100)
            else:v=smooth*.17*math.sin(math.pi*t/duration)**2
            values.append(struct.pack('<h',round(max(-.8,min(.8,v))*32767)))
        p=folder/('S_Table_'+kind+'.wav')
        with wave.open(str(p),'wb') as w:w.setparams((1,2,rate,len(values),'NONE','not compressed'));w.writeframes(b''.join(values))
        sound=bpy.data.sounds.load(str(p),check_existing=True);sound.name='Casino015 '+kind;sound.use_fake_user=True;sound['casino_sound']=kind;sound.pack()
    s['casino015_audio']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp;bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
out=Path(__file__).resolve().parents[1]/'SourceArt/Casino013'
for sound in bpy.data.sounds:
    if sound.get('casino_sound'):
        dest=out/('S_Table_'+sound['casino_sound']+'.wav');dest.write_bytes(bytes(sound.packed_file.data) if sound.packed_file else Path(bpy.path.abspath(sound.filepath)).read_bytes())
print('CASINO015_AUDIO_SAVED_EXPORTED')
