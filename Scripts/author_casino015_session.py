"""Author table camera/hand anchors, a supported cashier tray and session poses.

Run against the external master. All original geometry/actions remain in the file.
Exports only this edited kit after saving; never edits a game copy first.
"""
import sys,math,json,ast,hashlib,shutil,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from mathutils import Vector,Matrix
from persona_paths import require_master,MASTER,organize_master
require_master();ROOT=Path(__file__).resolve().parents[1];s=bpy.context.scene
if not s.get('casino015_session_authored'):
    stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
    backup=MASTER.parent/'Backups'/('persona_before_casino015_'+time.strftime('%Y%m%d_%H%M%S')+'.blend');backup.parent.mkdir(exist_ok=True);shutil.copy2(MASTER,backup)
    lib=bpy.data.collections['CASINO | Gameplay resources 013'];casino=bpy.data.collections['LOCATION | 03 Casino']
    anchors=bpy.data.collections.new('D09 | Table session anchors 015');casino.children.link(anchors)
    seats=[(-110,127,56),(110,127,56),(-200,-20,56),(200,-20,56)]
    rests=[(-146,83,83.8),(-70,83,83.8),(70,83,83.8),(146,83,83.8),(-158,25,83.8),(-158,-67,83.8),(158,-67,83.8),(158,25,83.8)]
    for table in [o for o in casino.all_objects if o.get('casino_role')=='Table']:
        at=Vector(table.location)
        for seat,(x,y,z) in enumerate(seats):
            eye=Vector((x,y,z+88))/100;focus=Vector((x*.28,y*.1,89))/100
            o=bpy.data.objects.new('Casino015 view %d %d'%(table['table_index'],seat),None);anchors.objects.link(o);o.empty_display_type='ARROWS';o.location=at+Vector((eye.x,-eye.y,eye.z));o['casino_role']='Camera';o['table_index']=table['table_index'];o['seat']=seat
            d=focus-eye;o['unreal_rotation']=[math.degrees(math.atan2(d.z,math.hypot(d.x,d.y))),math.degrees(math.atan2(d.y,d.x)),0]
            for side in range(2):
                q=rests[seat*2+side];h=bpy.data.objects.new('Casino015 rest hand %d %d %d'%(table['table_index'],seat,side),None);anchors.objects.link(h);h.empty_display_size=.05;h.location=at+Vector((q[0]/100,-q[1]/100,q[2]/100));h['casino_role']='RestHand';h['table_index']=table['table_index'];h['seat']=seat;h['side']=side
    g=next(c for c in bpy.data.collections if c.get('casino_resource')=='CashTray')
    for o in list(g.objects):o['source_only']=True;o.hide_render=True
    dark=bpy.data.materials['Tableplay | Charcoal'];light=bpy.data.materials['Tableplay | Metal']
    def box(name,at,size,mat):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free()
        for v in mesh.vertices:
            for i in range(3):v.co[i]*=size[i]
        mesh.materials.append(mat);o=bpy.data.objects.new(name,mesh);g.objects.link(o);o.location=at
    box('Cashier015 solid tray base',(0,0,.004),(.34,.22,.008),dark)
    for x in [-.166,.166]:box('Cashier015 side rim',(x,0,.012),(.008,.22,.016),light)
    for y in [-.106,.106]:box('Cashier015 end rim',(0,y,.012),(.324,.008,.016),light)
    # Independent table-specific Actions. Standard controls, author camera and
    # other scene animation are restored by the canonical organizer.
    rig=bpy.data.objects['Heist Occupant Rig'];previous=rig.animation_data.action
    layers=[]
    def activate(l,inside=False):
        layers.append((l,l.exclude));own=l.collection.name in {'HEIST | Occupant poses'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
    activate(bpy.context.view_layer.layer_collection)
    def update():bpy.context.view_layer.update()
    def solve(side,target,pole):
        update();a=rig.pose.bones['upperarm_'+side];b=rig.pose.bones['lowerarm_'+side];c=rig.pose.bones['hand_'+side];target=Vector(target);pole=Vector(pole);start=a.head.copy();axis=(target-start).normalized();dist=min((target-start).length,a.length+b.length-.002);v=pole-start;across=(v-axis*v.dot(axis)).normalized();x=(a.length*a.length-b.length*b.length+dist*dist)/(2*dist);joint=start+axis*x+across*math.sqrt(max(0,a.length*a.length-x*x))
        for p,end in [(a,joint),(b,target)]:
            m=p.matrix.copy();m=p.vector.rotation_difference(end-p.head).to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;m.translation=p.head;p.matrix=m;update()
        m=c.matrix.copy();m.translation=target;c.matrix=m;update()
    for name in ['TableIdle','TablePeek']:
        action=bpy.data.actions['Heist Seated'].copy();action.name='Casino015 '+name;action.use_fake_user=True;rig.animation_data.action=action
        for f in [1,9,19,29,41]:
            s.frame_set(f);update()
            for side,sign in [('l',1),('r',-1)]:solve(side,(sign*.36,-.37,.84) if name=='TableIdle' else (sign*.22,-.3,1.08),(sign*.58,-.12,.91))
            for p in rig.pose.bones:
                p.rotation_mode='QUATERNION'
                for ch in ['location','rotation_quaternion','scale']:p.keyframe_insert(ch,frame=f,group=p.name)
    rig.animation_data.action=previous
    for l,value in reversed(layers):l.exclude=value
    s['casino015_session_authored']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed externally';bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
# Export the saved kit and source-authored view/contact transforms.
OUT=ROOT/'SourceArt/Casino013';DATA=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest()
def activate(l,inside=False):
    own=l.collection.name in {'CASINO | Gameplay resources 013','HEIST | Occupant poses'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);TEMP=bpy.data.collections.new('Casino015 export transient');bpy.data.collections['11 | Техническое'].children.link(TEMP)
def enable(l):
    if l.collection==TEMP:l.exclude=False;return True
    found=[enable(c) for c in l.children]
    if any(found):l.exclude=False
    return any(found)
enable(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update()
text=(ROOT/'Scripts/export_progression.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='export');exec(compile(ast.get_source_segment(text,node),'<source tray export>','exec'),globals())
g=next(c for c in bpy.data.collections if c.get('casino_resource')=='CashTray');export('SM_CashTray',list(g.objects),Vector())
for row in DATA['tables']:
    base=next(o for o in bpy.data.collections['LOCATION | 03 Casino'].all_objects if o.get('casino_role')=='Table' and o['table_index']==row['index']);row['views']=[];row['rest_hands']=[]
    for seat in range(4):
        o=next(o for o in bpy.data.objects if o.get('casino_role')=='Camera' and o['table_index']==row['index'] and o['seat']==seat);p=o.location-base.location;row['views'].append({'position':[p.x*100,-p.y*100,p.z*100],'rotation':list(o['unreal_rotation'])})
        for side in range(2):
            h=next(o for o in bpy.data.objects if o.get('casino_role')=='RestHand' and o['table_index']==row['index'] and o['seat']==seat and o['side']==side);q=h.location-base.location;row['rest_hands'].append([q.x*100,-q.y*100,q.z*100])
# Reuse the proven animation-only FBX pipeline with independent new Actions.
script=(ROOT/'Scripts/export_casino013.py').read_text(encoding='utf-8-sig');start=script.index('    arm=src.data.copy()');end=script.index("(OUT/'manifest.json').write_text",start);body=script[start:end];src=bpy.data.objects['Heist Occupant Rig'];temp=TEMP
for kind in ['TableIdle','TablePeek']:
    src.animation_data.action=bpy.data.actions['Casino015 '+kind];s.frame_set(1);bpy.context.view_layer.update();exec(compile('if True:\n'+body,'<session pose FBX>','exec'),globals())
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO015_MASTER_SAVED_EXPORTED')
