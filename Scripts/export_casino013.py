"""Export only master-authored physical casino resources and dealer clips."""
import sys,json,hashlib,ast,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER
import bpy,bmesh
from mathutils import Vector,Matrix
require_master()
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'SourceArt/Casino013';OUT.mkdir(parents=True,exist_ok=True)
DATA={'meshes':{},'materials':{},'tables':[],'animations':[],'source':str(MASTER),'source_sha256':hashlib.sha256(MASTER.read_bytes()).hexdigest()}
PARTIAL='--tableplay-only' in sys.argv
if '--animations-only' in sys.argv or '--occupants-only' in sys.argv or '--resources-only' in sys.argv or PARTIAL:DATA=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));DATA['animations']=DATA['animations'] if '--occupants-only' in sys.argv or '--resources-only' in sys.argv or PARTIAL else [];DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest()
s=bpy.context.scene
def activate(layer,wanted):
    contained=layer.name in wanted
    child_results=[activate(c,wanted) for c in layer.children]
    if contained:
        def all_on(l):
            l.exclude=False
            for c in l.children:all_on(c)
        all_on(layer)
    elif any(child_results):layer.exclude=False
    else:layer.exclude=True
    return contained or any(child_results)
temp=bpy.data.collections.new('Casino export transient');TEMP=temp;bpy.data.collections['11 | Техническое'].children.link(temp)
activate(bpy.context.view_layer.layer_collection,{'CASINO | Gameplay resources 013','D09 | Animated dealers 013','D09 | Physical gaming tables 013','D09 | Cashier 013','Casino solo chair','HEIST | Occupant poses',temp.name})
s.frame_set(1);bpy.context.view_layer.update()
text=(ROOT/'Scripts/export_progression.py').read_text(encoding='utf-8-sig');tree=ast.parse(text);node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='export')
code=ast.get_source_segment(text,node).replace('bpy.context.scene.collection.objects.link(obj)','temp.objects.link(obj)')
exec(compile(code,'<shared FBX flatten>','exec'),globals())
for c in bpy.data.collections:
    if '--animations-only' not in sys.argv and '--occupants-only' not in sys.argv and c.get('casino_resource') and (not PARTIAL or c['casino_resource'] in {'CashBill','CashBundle','DuelGun'}):export('SM_'+c['casino_resource'],list(c.all_objects),Vector(c['export_origin']))
DATA['tables']=[]
for o in bpy.data.collections['LOCATION | 03 Casino'].all_objects:
    if o.get('casino_role')=='Table':
        at=o.location;exits=[]
        for seat in range(4):
            for role in ['ExitA','ExitB']:
                p=next((x for x in bpy.data.collections['LOCATION | 03 Casino'].all_objects if x.get('casino_role')==role and x.get('table_index')==o['table_index'] and x.get('seat')==seat),None)
                if p:exits.append([(p.location.x-at.x)*100,-(p.location.y-at.y)*100,p.location.z*100])
        DATA['tables'].append({'index':o['table_index'],'kind':o['table_kind'],'position':[at.x*100,-at.y*100,at.z*100],'exits':exits})
    if o.get('casino_role')=='Cashier':DATA['cashier']=[o.location.x*100,-o.location.y*100,o.location.z*100]
    if o.get('casino_role')=='CashierActor':DATA['cashier_actor']=[o.location.x*100,-o.location.y*100,o.location.z*100]
DATA['vehicle_camera']=[45,-40,127]
src=bpy.data.objects['Casino013 Dealer Rig Cards']
for kind in (['CashierIdle','CashierExchange'] if PARTIAL else [] if '--resources-only' in sys.argv else ['Seated','Driving'] if '--occupants-only' in sys.argv else ['Idle','Deal','Collect','Reveal','PushChips','Shuffle','RollDice','SpinWheel','Seated','Driving','PlayerReach','PlayerPeek','PlayerTap','PlayerStand','PlayerThrow','CashierIdle','CashierExchange']):
    modern=kind.startswith('Player') or kind.startswith('Cashier');src=bpy.data.objects['Heist Occupant Rig'] if kind in {'Seated','Driving'} or modern else bpy.data.objects['Casino013 Dealer Rig Cards']
    src.animation_data.action=bpy.data.actions[('Casino014 ' if modern else 'Heist ' if kind in {'Seated','Driving'} else 'Casino013 ')+kind];s.frame_set(1);bpy.context.view_layer.update()
    arm=src.data.copy();rig=bpy.data.objects.new('SK_Persona_Rig',arm);temp.objects.link(rig);bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
    for bone in arm.edit_bones:bone.head*=100;bone.tail*=100
    bpy.ops.object.mode_set(mode='OBJECT');rig.animation_data_create()
    for f in [1,9,19,29,41]:
        s.frame_set(f);bpy.context.view_layer.update()
        for bone in rig.pose.bones:
            m=src.pose.bones[bone.name].matrix_basis.copy();m.translation*=100;bone.rotation_mode='QUATERNION';bone.matrix_basis=m
            bone.keyframe_insert('location',frame=f,group=bone.name);bone.keyframe_insert('rotation_quaternion',frame=f,group=bone.name);bone.keyframe_insert('scale',frame=f,group=bone.name)
    s.unit_settings.scale_length=.01;s.render.fps=30;s.render.fps_base=1;s.frame_start=1;s.frame_end=41
    bpy.ops.export_scene.fbx(filepath=str(OUT/(('A_'+kind if kind in {'Seated','Driving'} else 'A_Casino_'+kind)+'.fbx')),use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,axis_forward='-Y',axis_up='Z',armature_nodetype='NULL',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS')
    if kind not in {'Seated','Driving'} and kind not in DATA['animations']:DATA['animations'].append(kind)
    bpy.data.objects.remove(rig,do_unlink=True)
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8')
print('CASINO013_EXPORT_OK')
