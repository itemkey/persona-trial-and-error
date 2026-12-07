"""A local animation pass: softer posture and grounded, slower CITY3 walks."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,math,shutil,argparse
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import curves,original_snapshot,digest_mesh,pblocation
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
import organize_blender_hierarchy as hierarchy
p=argparse.ArgumentParser();p.add_argument('--save',action='store_true');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
people=bpy.data.collections['FH | Ангелы'];people_set=set(people.all_objects)
master=PERSONA_MASTER
assert not s.get('calm_walk_revision'),'Already authored: adjust the independent calm actions locally.'
if not (OUT/'baseline.json').exists():
    shutil.copy2(master,OUT/'persona_01_before_calm_walk.blend')
    baseline={'architecture':geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects),
              'camera':camera_snapshot(s.camera),'unrelated':original_snapshot([o.name for o in bpy.data.objects if o not in people_set]),
              'meshes':{o.name:digest_mesh(o.data) for o in people.all_objects if o.type=='MESH'},
              'bones':{o.name:[(b.name,list(b.head_local),list(b.tail_local),b.parent.name if b.parent else None) for b in o.data.bones] for o in people.all_objects if o.type=='ARMATURE'},
              'render_path':s.render.filepath,'routes':{}}
    for letter in 'ABCDEFG':
        path=bpy.data.objects['FH Angel '+letter+' | Path']
        baseline['routes'][letter]={'start':list(path.location),'rotation':list(path.rotation_euler),'speed':path['speed_m_s'],'period':path['cycle_frames'],'phase':path['phase_frames']}
    (OUT/'baseline.json').write_text(json.dumps(baseline,ensure_ascii=False,default=list),encoding='utf-8')
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
report=[];controls=['Bone.005','Bone.006','Bone.007','Bone.011','Bone.008.L','Bone.008.R','Bone.004.L','Bone.004.R','Bone.003.L','Bone.003.R','Bone.014.L','Bone.014.R','Bone.013.L','Bone.013.R']
for index,letter in enumerate('ABCDEFG'):
    name='FH Angel '+letter;rig=bpy.data.objects[name+' | Rig'];path=bpy.data.objects[name+' | Path'];old_period=int(path['cycle_frames']);period=round(old_period*1.12)
    phase=round(float(path['phase_frames'])*period/old_period);speed=float(path['speed_m_s'])*.72;stride_gain=.72*period/old_period
    old_track=next(t for t in rig.animation_data.nla_tracks if not t.mute);old_action=old_track.strips[0].action;old_action.use_fake_user=True
    fcs={(fc.data_path,fc.array_index):fc for fc in curves(old_action)}
    def basis(bone,t):
        prefix='pose.bones["'+bone+'"]';loc=Vector([fcs[(prefix+'.location',i)].evaluate(t) if (prefix+'.location',i) in fcs else 0 for i in range(3)])
        q=Quaternion([fcs[(prefix+'.rotation_quaternion',i)].evaluate(t) if (prefix+'.rotation_quaternion',i) in fcs else (1 if i==0 else 0) for i in range(4)]);q.normalize()
        return Matrix.LocRotScale(loc,q,Vector((1,1,1)))
    def recorded_matrix(bone,t):
        b=rig.data.bones[bone]
        if b.parent:return recorded_matrix(b.parent.name,t)@b.parent.matrix_local.inverted()@b.matrix_local@basis(bone,t)
        return b.matrix_local@basis(bone,t)
    old_track.name='ARCHIVE | Recorded walk before calm posture';old_track.mute=True
    rig.animation_data.action=None
    for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4);pb.rotation_mode='QUATERNION'
    # Archive the travel action as well; new speed and grounding remain independent.
    old_route=path.animation_data.action;old_route.use_fake_user=True;route=old_route.copy();route.name=name+' | Calm route';path.animation_data.action=route
    path.animation_data.action_slot=route.slots[0]
    for fc in curves(route):
        if fc.data_path!='location':continue
        if fc.array_index in [0,1]:
            origin=fc.evaluate(1)
            for k in fc.keyframe_points:
                k.co.y=origin+(k.co.y-origin)*.72;k.handle_left.y=origin+(k.handle_left.y-origin)*.72;k.handle_right.y=origin+(k.handle_right.y-origin)*.72
        else:
            fc.keyframe_points.clear()
            for m in list(fc.modifiers):fc.modifiers.remove(m)
            fc.keyframe_points.insert(1,0)
        fc.update()
    for frame in range(1,period+2):
        s.frame_set(frame)
        t=1+(frame-1)*old_period/period
        # The recorded timing stays; smaller foot excursions agree with root travel.
        feet={}
        for side,sign in [('L',1),('R',-1)]:
            pb=rig.pose.bones['Bone.004.'+side];mat=recorded_matrix(pb.name,t);pos=mat.translation.copy();rest=pb.bone
            pos.x=rest.head_local.x+(pos.x-rest.head_local.x)*.5;pos.y*=stride_gain
            pos.z=rest.head_local.z+max(0,pos.z-rest.head_local.z)*.65
            q=rest.matrix_local.to_quaternion().slerp(mat.to_quaternion(),.65)
            feet[side]=(pos,q)
        pelvis=rig.pose.bones['Bone.005'];old=recorded_matrix(pelvis.name,t);hip=old.translation.copy();hip.x*=.3;hip.y*=.25
        hip.z=pelvis.bone.head_local.z+.008
        # Keep a soft, nearly straight support knee while respecting both IK reaches.
        for side,sign in [('L',1),('R',-1)]:
            ankle=feet[side][0];upper=rig.data.bones['Bone.001.'+side];lower=rig.data.bones['Bone.002.'+side]
            leg=(upper.length+lower.length)*.993;dx=hip.x+sign*.4-ankle.x;dy=hip.y-ankle.y
            hip.z=min(hip.z,ankle.z+math.sqrt(max(.1,leg*leg-dx*dx-dy*dy)))
        pelvis.matrix_basis=basis(pelvis.name,t);pelvis.rotation_quaternion=Quaternion().slerp(pelvis.rotation_quaternion,.30)
        pblocation(rig,pelvis.name,hip-pelvis.bone.head_local)
        for bone in ['Bone.006','Bone.007','Bone.011']:
            pb=rig.pose.bones[bone];pb.matrix_basis=basis(bone,t);pb.location*=.3;pb.rotation_quaternion=Quaternion().slerp(pb.rotation_quaternion,.3)
        bpy.context.view_layer.update()
        for side,sign in [('L',1),('R',-1)]:
            clav=rig.pose.bones['Bone.008.'+side];rest=clav.bone.matrix_local.copy()
            restq=Quaternion((0,1,0),math.radians(7)*sign)@rest.to_quaternion()
            desired=restq.to_matrix().to_4x4();desired.translation=rest.translation
            clav.matrix=clav.parent.matrix@clav.parent.bone.matrix_local.inverted()@desired
            foot=rig.pose.bones['Bone.004.'+side];pos,q=feet[side];foot.matrix=Matrix.LocRotScale(pos,q,Vector((1,1,1)))
            pole=rig.pose.bones['Bone.003.'+side];pm=pole.bone.matrix_local.copy();pm.translation=Vector((sign*.4,-1.7+pos.y*.25,1.4));pole.matrix=pm
        bpy.context.view_layer.update()
        for side,sign in [('L',1),('R',-1)]:
            shoulder=rig.pose.bones['Bone.009.'+side].head.copy();hand=rig.pose.bones['Bone.014.'+side]
            oldhand=recorded_matrix(hand.name,t);swing=(oldhand.translation.y-old.translation.y)*.32
            direction=Vector((sign*.13,swing,-1.84)).normalized()
            length=(rig.data.bones['Bone.009.'+side].length+rig.data.bones['Bone.010.'+side].length)*.975
            pos=shoulder+direction*length
            q=hand.bone.matrix_local.to_quaternion().slerp(oldhand.to_quaternion(),.2);hand.matrix=Matrix.LocRotScale(pos,q,Vector((1,1,1)))
            bpy.context.view_layer.update()
            elbow=rig.pose.bones['Bone.013.'+side];pm=elbow.bone.matrix_local.copy();pm.translation=shoulder+Vector((sign*.16,.75,-.9));elbow.matrix=pm
        bpy.context.view_layer.update()
        for bone in controls:
            pb=rig.pose.bones[bone];pb.keyframe_insert('location',frame=frame);pb.keyframe_insert('rotation_quaternion',frame=frame)
    action=rig.animation_data.action;action.name=name+' | Calm relaxed walk';action.use_fake_user=True
    for fc in curves(action):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    rig.animation_data.action=None
    track=rig.animation_data.nla_tracks.new();track.name='Calm walk — relaxed shoulders and planted steps'
    st=track.strips.new(action.name,1-phase,action);st.action_frame_start=1;st.action_frame_end=period+1;st.repeat=math.ceil((601+phase)/period)+1;st.blend_type='REPLACE';st.extrapolation='NOTHING'
    path['speed_m_s']=speed;path['cycle_frames']=period;path['phase_frames']=phase;path['gait_source']=action.name;path['gait_type']='Calm recorded timing: lowered shoulders, loose arms, shorter stride and near-straight support knee'
    report.append({'actor':name,'old_period':old_period,'new_period':period,'speed_m_s':speed,'stride_gain':stride_gain,'phase':phase})
    print('CALM_ACTION '+name,flush=True)
# Bake sole grounding on evaluated deformed geometry, retaining standard F-curves.
samples={letter:[] for letter in 'ABCDEFG'}
for frame in range(1,max(r['new_period'] for r in report)+1):
    s.frame_set(frame);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    for letter in 'ABCDEFG':
        path=bpy.data.objects['FH Angel '+letter+' | Path']
        if frame>path['cycle_frames']:continue
        ob=bpy.data.objects['FH Angel '+letter+' | Body'];ev=ob.evaluated_get(deps);mesh=ev.to_mesh()
        minimum=min((ev.matrix_world@v.co).z for v in mesh.vertices);ev.to_mesh_clear();samples[letter].append(.006-minimum+path.location.z)
for letter in 'ABCDEFG':
    path=bpy.data.objects['FH Angel '+letter+' | Path'];fc=next(fc for fc in curves(path.animation_data.action) if fc.data_path=='location' and fc.array_index==2)
    fc.keyframe_points.clear()
    for frame,value in enumerate(samples[letter]+[samples[letter][0]],1):k=fc.keyframe_points.insert(frame,value,options={'FAST'});k.interpolation='LINEAR'
    fc.update();fc.modifiers.new('CYCLES');path['grounding']='Calm pose: evaluated sole vertices, 6 mm clearance, periodic baked height'
s.frame_set(1);bpy.context.view_layer.update()
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==baseline['architecture']
assert camera_snapshot(s.camera)==baseline['camera']
assert {o.name:digest_mesh(o.data) for o in people.all_objects if o.type=='MESH'}==baseline['meshes']
s['calm_walk_revision']='2026-11-17: relaxed shoulders and arms, soft near-straight support knees, 28% slower travel with matched shorter steps'
(OUT/'authoring.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
if args.save:
    t=bpy.data.texts.get('Fashion | Calm walk.py') or bpy.data.texts.new('Fashion | Calm walk.py');t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(master));print('CALM_WALKS_SAVED',flush=True)
else:
    s.render.filepath=str(OUT/'calm_preview.png');bpy.ops.render.render(write_still=True)
