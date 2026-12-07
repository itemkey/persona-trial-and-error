"""Local casino corrections in the current external master, then selected exports."""
import sys,math,json,ast,hashlib,shutil,time
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene;ROOT=Path(__file__).resolve().parents[1]
stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
shutil.copy2(MASTER,MASTER.parent/'Backups'/('persona_before_casino016_'+time.strftime('%Y%m%d_%H%M%S')+'.blend'))
lib=bpy.data.collections['CASINO | Gameplay resources 013'];original_frame=s.frame_current;layers=[]
def remember(l):
 layers.append((l,l.exclude))
 for c in l.children:remember(c)
remember(bpy.context.view_layer.layer_collection)
def activate(l,inside=False):
    own=l.collection.name in {'HEIST | Occupant poses','CASINO | Gameplay resources 013'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
def tray(key,w,d):
    c=next(c for c in lib.children if c.get('casino_resource')==key)
    for o in c.objects:o['source_only']=True;o.hide_render=True
    rings=[(w/2,d/2,0),(w/2,d/2,.016),(w/2-.008,d/2-.008,.016),(w/2-.008,d/2-.008,.006)]
    verts=[(x*wx,y*dy,z) for wx,dy,z in rings for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    faces=[(3,2,1,0),(12,13,14,15)]
    for a,b in [(0,4),(4,8),(8,12)]:
        for i in range(4):j=(i+1)%4;faces.append((a+i,a+j,b+j,b+i))
    mesh=bpy.data.meshes.new('Casino016 '+key);mesh.from_pydata(verts,[],faces);mesh.materials.append(bpy.data.materials['Tableplay | Charcoal']);mesh.materials.append(bpy.data.materials['Tableplay | Metal'])
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert all(e.is_manifold for e in bm.edges);assert bm.calc_volume()>0;bm.to_mesh(mesh);bm.free()
    mesh.update()
    for p in mesh.polygons:p.material_index=1 if p.center.z>.008 else 0
    o=bpy.data.objects.new('Casino016 '+key+' seamless tray',mesh);c.objects.link(o)
for key,w,d in [('CashTray',.34,.22),('InventoryTray',.24,.12),('PlayingRack',.24,.10),('Muck',.18,.13)]:tray(key,w,d)
# A ball and result marker remain editable assets; the existing felt/wheel are reused.
c=bpy.data.collections.get('Casino016 RouletteBall')
if not c:
    c=bpy.data.collections.new('Casino016 RouletteBall');lib.children.link(c);c['casino_resource']='RouletteBall';c['export_origin']=[0,0,0]
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=.008);mesh=bpy.data.meshes.new('Casino016 roulette ball');bm.to_mesh(mesh);bm.free();mesh.materials.append(bpy.data.materials['Tableplay | Off white']);o=bpy.data.objects.new('Casino016 roulette ball',mesh);c.objects.link(o)
# Chair-specific legs: grounded soles, knees forward, pelvis above the cushion.
rig=bpy.data.objects['Heist Occupant Rig'];previous=rig.animation_data.action
def update():bpy.context.view_layer.update()
def solve(a_name,b_name,c_name,target,pole):
    update();a,b,c=[rig.pose.bones[n] for n in [a_name,b_name,c_name]];target=Vector(target);pole=Vector(pole);start=a.head.copy();axis=(target-start).normalized();dist=min((target-start).length,a.length+b.length-.002);v=pole-start;across=(v-axis*v.dot(axis)).normalized();x=(a.length*a.length-b.length*b.length+dist*dist)/(2*dist);joint=start+axis*x+across*math.sqrt(max(0,a.length*a.length-x*x))
    for p,end in [(a,joint),(b,target)]:
        m=p.matrix.copy();m=p.vector.rotation_difference(end-p.head).to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;m.translation=p.head;p.matrix=m;update()
    m=c.matrix.copy();m.translation=target;c.matrix=m;update()
for kind in ['TableIdle','TablePeek','TableLounge']:
    action=bpy.data.actions['Heist Seated'].copy();action.name='Casino016 '+kind;action.use_fake_user=True;rig.animation_data.action=action
    for f in [1,9,19,29,41]:
        s.frame_set(f);update();p=rig.pose.bones['pelvis'];m=p.matrix.copy();m.translation.z=.65;p.matrix=m;update()
        for side,sign in [('l',1),('r',-1)]:
            z=rig.data.bones['foot_'+side].head_local.z;solve('thigh_'+side,'calf_'+side,'foot_'+side,(sign*.14,-.30,z),(sign*.18,-1,.60))
            foot=rig.pose.bones['foot_'+side];m=foot.matrix.copy();m=foot.vector.rotation_difference(Vector((0,-.18,0))).to_matrix().to_4x4()@Matrix.Translation(-foot.head)@m;m.translation=foot.head;foot.matrix=m
            goal=(sign*.36,-.37,.84) if kind=='TableIdle' else (sign*.22,-.30,1.08) if kind=='TablePeek' else (sign*.17,-.16,.72)
            solve('upperarm_'+side,'lowerarm_'+side,'hand_'+side,goal,(sign*.57,-.15,1.0))
        for p in rig.pose.bones:
            p.rotation_mode='QUATERNION'
            for ch in ['location','rotation_quaternion','scale']:p.keyframe_insert(ch,frame=f,group=p.name)
rig.animation_data.action=previous
# Record inspection layout in the saved source rather than inventing asset positions in exports.
lib['casino016_public_inspection']=[70.0,0.0,21.0]
lib['casino016_dice_inspection']=[70.0,0.0,12.0]
s['casino016_authored']=True
for l,v in layers:l.exclude=v
s.frame_set(original_frame);organize_master()
assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed; reload and merge this task only'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
# Only now export this task's source geometry and independent animation clips.
OUT=ROOT/'SourceArt/Casino013';DATA=json.loads((OUT/'manifest.json').read_bytes());DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest();DATA['inspection']={'cards':[70,0,21],'dice':[70,0,12]}
activate(bpy.context.view_layer.layer_collection);TEMP=bpy.data.collections.new('Casino016 export temporary');bpy.data.collections['11 | Техническое'].children.link(TEMP)
def enable(l):
    if l.collection==TEMP:l.exclude=False;return True
    sub=[enable(c) for c in l.children]
    if any(sub):l.exclude=False
    return any(sub)
enable(bpy.context.view_layer.layer_collection);s.frame_set(1);update()
source=(ROOT/'Scripts/export_progression.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='export');exec(compile(ast.get_source_segment(source,node),'<casino016 mesh export>','exec'),globals())
for key in ['CashTray','InventoryTray','PlayingRack','Muck','RouletteBall']:
    c=next(c for c in lib.children if c.get('casino_resource')==key);export('SM_'+key,list(c.objects),Vector(c.get('export_origin',[0,0,0])))
source=(ROOT/'Scripts/export_casino013.py').read_text(encoding='utf-8-sig');start=source.index('    arm=src.data.copy()');end=source.index("(OUT/'manifest.json').write_text",start);body=source[start:end];src=rig;temp=TEMP
for kind in ['TableIdle','TablePeek','TableLounge']:
    src.animation_data.action=bpy.data.actions['Casino016 '+kind];s.frame_set(1);update();exec(compile('if True:\n'+body,'<casino016 pose export>','exec'),globals())
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO016_SAVED_EXPORTED')
