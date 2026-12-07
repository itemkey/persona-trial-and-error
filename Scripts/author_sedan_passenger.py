"""Author the passenger pose on a private working rig, keeping the shared seated action intact."""
import bpy,sys,shutil,datetime
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,check_master

master=require_master()
stamp=master.stat().st_mtime_ns
s=bpy.context.scene
name='Heist SedanPassenger'
src=bpy.data.objects['Heist Occupant Rig']
rig=src.copy()
s.collection.objects.link(rig)
frame,sub=s.frame_current,s.frame_subframe
write='--save-passenger' in sys.argv
if write:
    assert name not in bpy.data.actions
    action=bpy.data.actions['Heist Seated'].copy()
    action.name=name
    action.use_fake_user=True
rig.animation_data.action=bpy.data.actions[name]
s.frame_set(1)
update=bpy.context.view_layer.update
update()
if write:
    for suffix,sign in [('l',1),('r',-1)]:
        for joint,delta in [('upperarm',(-.01,-.06,-.27)),('lowerarm',(-.065,-.18,-.074)),('hand',(-.035,-.14,-.023))]:
            bone=rig.pose.bones[joint+'_'+suffix]
            target=Vector((sign*delta[0],*delta[1:]))
            mat=bone.vector.rotation_difference(target).to_matrix().to_4x4() @ bone.matrix
            mat.translation=bone.head
            bone.matrix=mat
            update()
            for f in [1,31]:
                for key in ['location','rotation_quaternion','scale']:
                    bone.keyframe_insert(key,frame=f,group=bone.name)
for f in (1,16,31):
    s.frame_set(f)
    update()
    for suffix in 'lr':
        for joint in ['upperarm','lowerarm','hand']:
            b=rig.pose.bones[joint+'_'+suffix]
            assert max(abs(b.head.x),abs(b.tail.x))<.26,(b.name,b.head,b.tail)
            if f==1:print(b.name,b.head,b.tail)
bpy.data.objects.remove(rig,do_unlink=True)
s.frame_set(frame,subframe=sub)
check_master()
if write:
    assert master.stat().st_mtime_ns==stamp
    shutil.copy2(master,master.parent/'Backups'/('before_sedan_passenger_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.blend'))
    assert master.stat().st_mtime_ns==stamp
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(master))
print('SEDAN_PASSENGER_OK')
