"""Merge only this casino task into the current canonical master, then export."""
import sys,math,json,ast,hashlib,shutil,time,wave,struct,random
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene;ROOT=Path(__file__).resolve().parents[1]
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest();backup=MASTER.parent/'Backups'/('persona_before_casino016_refine_'+time.strftime('%Y%m%d_%H%M%S')+'.blend');shutil.copy2(MASTER,backup)
lib=bpy.data.collections['CASINO | Gameplay resources 013'];original_frame=s.frame_current;layers=[]
def remember(l):
    layers.append((l,l.exclude))
    for c in l.children:remember(c)
remember(bpy.context.view_layer.layer_collection)
def activate(l,inside=False):
    own=l.collection.name in {'HEIST | Occupant poses','CASINO | Gameplay resources 013'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
rig=bpy.data.objects['Heist Occupant Rig'];previous=rig.animation_data.action
# Reuse the local IK solver without executing the authoring script itself.
source=(ROOT/'Scripts/author_casino016.py').read_text(encoding='utf-8-sig')
for n in ast.parse(source).body:
    if isinstance(n,ast.FunctionDef) and n.name in {'update','solve'}:exec(compile(ast.get_source_segment(source,n),'<casino016 IK>','exec'),globals())
for kind in ['PlayerReach','PlayerTap','PlayerStand','PlayerThrow']:
    name='Casino016 '+kind;action=bpy.data.actions.get(name)
    if not action:action=bpy.data.actions['Casino014 '+kind].copy();action.name=name;action.use_fake_user=True
    rig.animation_data.action=action
    for f in [1,9,19,29,41]:
        s.frame_set(f);update();p=rig.pose.bones['pelvis'];m=p.matrix.copy();m.translation.z=.65;p.matrix=m;update()
        for side,sign in [('l',1),('r',-1)]:
            z=rig.data.bones['foot_'+side].head_local.z;solve('thigh_'+side,'calf_'+side,'foot_'+side,(sign*.14,-.30,z),(sign*.18,-1,.60))
            foot=rig.pose.bones['foot_'+side];m=foot.matrix.copy();m=foot.vector.rotation_difference(Vector((0,-.18,0))).to_matrix().to_4x4()@Matrix.Translation(-foot.head)@m;m.translation=foot.head;foot.matrix=m
        for p in rig.pose.bones:
            p.rotation_mode='QUATERNION'
            for ch in ['location','rotation_quaternion','scale']:p.keyframe_insert(ch,frame=f,group=p.name)
rig.animation_data.action=previous
for key in ['CashTray','InventoryTray','PlayingRack','Muck']:
    c=next(c for c in lib.children if c.get('casino_resource')==key)
    for o in c.objects:
        if o.get('source_only'):continue
        uv=o.data.uv_layers.get('UVMap') or o.data.uv_layers.new(name='UVMap')
        for p in o.data.polygons:
            for i in p.loop_indices:
                v=o.data.vertices[o.data.loops[i].vertex_index].co;uv.data[i].uv=(v.x*3+.5,v.y*3+.5)
# The functional European wheel has coloured numbered pockets and a visible ball.
c=next(c for c in lib.children if c.get('casino_resource')=='Wheel')
if not c.get('casino016_wheel'):
    for o in c.objects:o['source_only']=True;o.hide_render=True
    c['export_origin']=[0,0,0]
    mats=[bpy.data.materials[n] for n in ['Tableplay | Charcoal','Tableplay | Metal','Tableplay | Off white']]
    # Existing red/green casino materials keep the established subdued palette.
    for name,color in [('Casino016 | Pocket red',(.28,.035,.035,1)),('Casino016 | Pocket green',(.035,.18,.11,1))]:
        m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=color;m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.75;mats.append(m)
    sequence=[0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26]
    reds={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
    vertices=[];faces=[];slots=[]
    def band(inner,outer,z,slot,segments=148):
        base=len(vertices)
        for radius in [inner,outer]:
            for i in range(segments):a=math.tau*i/segments;vertices.append((radius*math.cos(a),radius*math.sin(a),z))
        for i in range(segments):j=(i+1)%segments;faces.append((base+i,base+j,base+segments+j,base+segments+i));slots.append(slot)
    band(.0,.25,.012,0);band(.25,.33,.02,1);band(.33,.355,.025,0);band(.435,.47,.045,1)
    for i,number in enumerate(sequence):
        a=math.tau*i/37;lo=a-math.pi/37+.001;hi=a+math.pi/37-.001;base=len(vertices)
        vertices.extend([(r*math.cos(t),r*math.sin(t),.039) for r,t in [(.355,lo),(.435,lo),(.435,hi),(.355,hi)]]);faces.append(tuple(range(base,base+4)));slots.append(4 if number==0 else 3 if number in reds else 0)
        text=bpy.data.curves.new('Casino016 pocket '+str(number),'FONT');text.body=str(number);text.size=.023;text.align_x=text.align_y='CENTER';text.materials.append(mats[2]);o=bpy.data.objects.new('Casino016 pocket '+str(number),text);c.objects.link(o);o.location=(.397*math.cos(a),.397*math.sin(a),.040);o.rotation_euler.z=a-math.pi/2
    mesh=bpy.data.meshes.new('Casino016 functional wheel');mesh.from_pydata(vertices,[],faces)
    for m in mats:mesh.materials.append(m)
    for p,slot in zip(mesh.polygons,slots):p.material_index=slot
    uv=mesh.uv_layers.new(name='UVMap')
    for p in mesh.polygons:
        for i in p.loop_indices:v=mesh.vertices[mesh.loops[i].vertex_index].co;uv.data[i].uv=(v.x+.5,v.y+.5)
    o=bpy.data.objects.new('Casino016 wheel bands and pockets',mesh);c.objects.link(o);c['casino016_wheel']=True
# A short dry click, packed into the master before its export to Unreal.
if not any(x.get('casino_sound')=='Dry' for x in bpy.data.sounds):
    folder=MASTER.parent/'Assets/TableFoley016';folder.mkdir(parents=True,exist_ok=True);p=folder/'S_Table_Dry.wav';rate=24000;values=[];rng=random.Random(16)
    for i in range(3120):
        t=i/rate;v=(rng.uniform(-1,1)*.28+math.sin(t*math.tau*2400)*.10)*math.exp(-t*95)+rng.uniform(-1,1)*.10*math.exp(-abs(t-.045)*220);values.append(struct.pack('<h',round(v*32767)))
    with wave.open(str(p),'wb') as w:w.setparams((1,2,rate,len(values),'NONE','not compressed'));w.writeframes(b''.join(values))
    sound=bpy.data.sounds.load(str(p));sound.name='Casino016 Dry';sound.use_fake_user=True;sound['casino_sound']='Dry';sound.pack()
for l,v in layers:l.exclude=v
s.frame_set(original_frame);organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed: reload and merge only casino changes'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
OUT=ROOT/'SourceArt/Casino013';DATA=json.loads((OUT/'manifest.json').read_bytes());DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest();DATA['wheel_sequence']=sequence if 'sequence' in globals() else [0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26]
activate(bpy.context.view_layer.layer_collection);TEMP=bpy.data.collections.new('Casino016 export temporary');bpy.data.collections['11 | Техническое'].children.link(TEMP)
def enable(l):
    if l.collection==TEMP:l.exclude=False;return True
    sub=[enable(c) for c in l.children]
    if any(sub):l.exclude=False
    return any(sub)
enable(bpy.context.view_layer.layer_collection);s.frame_set(1);update()
source=(ROOT/'Scripts/export_progression.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='export');exec(compile(ast.get_source_segment(source,node),'<casino016 mesh export>','exec'),globals())
for key in ['CashTray','InventoryTray','PlayingRack','Muck','Wheel']:
    c=next(c for c in lib.children if c.get('casino_resource')==key);export('SM_'+key,list(c.objects),Vector(c.get('export_origin',[0,0,0])))
source=(ROOT/'Scripts/export_casino013.py').read_text(encoding='utf-8-sig');start=source.index('    arm=src.data.copy()');end=source.index("(OUT/'manifest.json').write_text",start);body=source[start:end];src=rig;temp=TEMP
for kind in ['PlayerReach','PlayerTap','PlayerStand','PlayerThrow']:
    src.animation_data.action=bpy.data.actions['Casino016 '+kind];s.frame_set(1);update();exec(compile('if True:\n'+body,'<casino016 pose export>','exec'),globals())
for sound in bpy.data.sounds:
    if sound.get('casino_sound')=='Dry':(OUT/'S_Table_Dry.wav').write_bytes(bytes(sound.packed_file.data))
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO016_REFINEMENT_SAVED_EXPORTED')
