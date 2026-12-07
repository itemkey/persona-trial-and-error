"""Author independent table-duel clips in the current canonical master first."""
import sys,math,json,ast,hashlib,shutil,time
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,check_master
require_master();s=bpy.context.scene;ROOT=Path(__file__).resolve().parents[1]
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
backup=MASTER.parent/'Backups'/('persona_before_casino017_'+time.strftime('%Y%m%d_%H%M%S')+'.blend');shutil.copy2(MASTER,backup)
frame=s.frame_current;layers=[]
def remember(l):
    layers.append((l,l.exclude))
    for c in l.children:remember(c)
remember(bpy.context.view_layer.layer_collection)
def activate(l,inside=False):
    own=l.collection.name in {'HEIST | Occupant poses','D09 | Animated dealers 013','CASINO | Gameplay resources 013'}
    sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
text=(ROOT/'Scripts/author_casino016.py').read_text(encoding='utf-8-sig')
for n in ast.parse(text).body:
    if isinstance(n,ast.FunctionDef) and n.name in {'update','solve'}:exec(compile(ast.get_source_segment(text,n),'<source IK>','exec'),globals())
clips=[];previous={}
for dealer in [False,True]:
    rig=bpy.data.objects['Casino013 Dealer Rig Cards' if dealer else 'Heist Occupant Rig'];previous[rig.name]=rig.animation_data.action
    base=bpy.data.actions['Casino013 Idle' if dealer else 'Casino016 TableIdle']
    for kind in ['Pickup','Aim','Fire','Return']:
        name=('Dealer' if dealer else 'Player')+'Duel'+kind
        action=base.copy();action.name='Casino017 '+name;action.use_fake_user=True;action.asset_mark();rig.animation_data.action=action
        for f,t in [(1,0),(9,.2),(19,.45),(29,.7),(41,1)]:
            s.frame_set(f);update()
            rest=rig.pose.bones['hand_r'].head.copy();grasp=Vector((-.20,-.52,.88));aim=Vector((-.22,-.58,1.20 if dealer else 1.15))
            if kind=='Pickup':goal=rest.lerp(grasp,min(1,t*2)) if t<.5 else grasp.lerp(aim,(t-.5)*2)
            elif kind=='Aim':goal=aim+Vector((0,0,math.sin(t*math.tau)*.003))
            elif kind=='Fire':goal=aim+Vector((0,math.sin(t*math.pi)*.06,math.sin(t*math.pi)*.045))
            else:goal=aim.lerp(grasp,min(1,t*2)) if t<.5 else grasp.lerp(rest,(t-.5)*2)
            solve('upperarm_r','lowerarm_r','hand_r',goal,(-.56,-.18,1.02))
            for p in rig.pose.bones:
                p.rotation_mode='QUATERNION'
                for ch in ['location','rotation_quaternion','scale']:p.keyframe_insert(ch,frame=f,group=p.name)
        clips.append((name,rig.name,action.name))
for name,a in previous.items():bpy.data.objects[name].animation_data.action=a
lib=bpy.data.collections['CASINO | Gameplay resources 013']
timings=dict(dice_roll_seconds=3.0,dice_dealer_roll_seconds=4.0,duel_pickup_seconds=1.1,duel_hold_seconds=1.8,duel_fire_seconds=.65,duel_return_seconds=1.0)
lib['casino017_timings']=json.dumps(timings);lib['casino017_duel_clips']=json.dumps(clips)
lib['casino017_gun_forward']=[0.,-1.,0.];lib['casino017_gun_grip_cm']=[0.,4.5,2.5];lib['casino017_gun_muzzle_cm']=[0.,-15.5,7.3]
for l,v in layers:l.exclude=v
s.frame_set(frame);check_master()
assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed: reload and merge only this task'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
# Export only after the editable animations and timing source have been saved.
OUT=ROOT/'SourceArt/Casino013';DATA=json.loads((OUT/'manifest.json').read_bytes());DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest();DATA['casino017_timings']=timings
activate(bpy.context.view_layer.layer_collection);temp=bpy.data.collections.new('Casino017 export transient');bpy.data.collections['11 | Техническое'].children.link(temp)
def enable(l):
    own=l.collection==temp;sub=[enable(c) for c in l.children]
    if own or any(sub):l.exclude=False
    return own or any(sub)
enable(bpy.context.view_layer.layer_collection)
text=(ROOT/'Scripts/export_casino013.py').read_text(encoding='utf-8-sig');start=text.index('    arm=src.data.copy()');end=text.index("(OUT/'manifest.json').write_text",start);body=text[start:end]
for kind,rig_name,action_name in clips:
    src=bpy.data.objects[rig_name];src.animation_data.action=bpy.data.actions[action_name];s.frame_set(1);update();exec(compile('if True:\n'+body,'<017 selected animation export>','exec'),globals())
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO017_MASTER_SAVED_EXPORTED',DATA['source_sha256'])
