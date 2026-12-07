"""Final master edits: visible contacts and editable seated actor animations."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,math,runpy,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
helpers=runpy.run_path(str(ROOT/'Scripts/finish_heist_quality.py'));scene=helpers['scene'];union=helpers['union']
for sn,rootname in [('05 | Bank','LOCATION | 05 Bank'),('06 | Train Heist','LOCATION | 06 Train Heist')]:
 scene(sn);root=bpy.data.collections[rootname]
 if root.get('contact_revision'):continue
 for prefix in ['Road verge','Physical perimeter']:
  group=[o for o in root.all_objects if o.name.startswith(prefix) and o.type=='MESH'];union(group,prefix+' continuous')
 for o in root.all_objects:
  if o.get('heist_role')=='Cordon':
   if o.get('heist_index')==0:o.location.x=127.65
   for c in o.children:c.location.z+=.03
  if o.name.startswith('Sleeper'):
   # Road and perimeter undersides are hidden contacts; sink sleepers 3 cm.
   o.location.z-=.03
 root['contact_revision']=1
scene('Library | Heist sedan');car=bpy.data.collections['VEHICLE | Heist sedan']
if not car.get('contact_revision'):
 bpy.data.objects['Car Hood'].location.z+=.03
 for n in ['Car HeadlightL','Car HeadlightR']:bpy.data.objects[n].location.x+=.03
 car['contact_revision']=1
# Author a game-compatible copy, keeping every original rig, action and driver intact.
project=bpy.data.collections['PERSONA | PROJECT'];parent=bpy.data.collections['02 | Персонажи']
cat=bpy.data.collections.get('HEIST | Occupant poses')
if cat and '--rebuild-occupants' in sys.argv:
 for obj in list(cat.all_objects):
  assert obj.name=='Heist Occupant Rig' or obj.name.startswith('Heist seated ')
  bpy.data.objects.remove(obj,do_unlink=True)
 bpy.data.collections.remove(cat);cat=None
 if bpy.data.scenes.get('Library | Heist occupants'):bpy.data.scenes.remove(bpy.data.scenes['Library | Heist occupants'])
 for name in ['Heist Seated','Heist Driving']:
  if bpy.data.actions.get(name):bpy.data.actions.remove(bpy.data.actions[name])
if not cat:
 # Evaluate bone parents and object transforms in a scene containing the source.
 # Excluded objects retain identity caches, which are not valid skin bind matrices.
 src=bpy.data.objects['Armature.007'];sources=[bpy.data.objects[n] for n in ['Body.007','Head.007']]
 reference=bpy.data.scenes.new('Heist temporary source reference');bpy.context.window.scene=reference
 for obj in [src]+sources:reference.collection.objects.link(obj)
 old_pose=src.data.pose_position;src.data.pose_position='REST';bpy.context.view_layer.update()
 src_world=src.matrix_world.copy();source_world={obj.name:obj.matrix_world.copy() for obj in sources}
 points=[source_world[o.name]@v.co for o in sources for v in o.data.vertices];low=min(p.z for p in points);factor=1.8/(max(p.z for p in points)-low);T=Matrix.Scale(factor,4)@Matrix.Translation((0,0,-low))
 cat=bpy.data.collections.new('HEIST | Occupant poses');parent.children.link(cat)
 s=bpy.data.scenes.new('Library | Heist occupants');s.collection.children.link(cat);bpy.context.window.scene=s;s.unit_settings.system='METRIC'
 mapping={'Root':'root','Bone.005':'pelvis','Bone.006':'spine_01','Bone.007':'spine_02','Bone.011':'head','Bone.008.L':'clavicle_l','Bone.009.L':'upperarm_l','Bone.010.L':'lowerarm_l','Bone.012.L':'hand_l','Bone.008.R':'clavicle_r','Bone.009.R':'upperarm_r','Bone.010.R':'lowerarm_r','Bone.012.R':'hand_r','Bone.001.L':'thigh_l','Bone.002.L':'calf_l','Bone.003.L.001':'foot_l','Bone.001.R':'thigh_r','Bone.002.R':'calf_r','Bone.003.R.001':'foot_r'}
 parents={'pelvis':'root','spine_01':'pelvis','spine_02':'spine_01','head':'spine_02'}
 for side in ['l','r']:
  for child,pa in [('clavicle','spine_02'),('upperarm','clavicle_'+side),('lowerarm','upperarm_'+side),('hand','lowerarm_'+side),('thigh','pelvis'),('calf','thigh_'+side),('foot','calf_'+side)]:parents[child+'_'+side]=pa
 arm=bpy.data.armatures.new('Heist occupant skeleton');rig=bpy.data.objects.new('Heist Occupant Rig',arm);cat.objects.link(rig);rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
 for old,new in mapping.items():
  a=src.data.bones[old];b=arm.edit_bones.new(new);b.head=T@src_world@a.head_local;b.tail=T@src_world@a.tail_local;b.align_roll((T@src_world).to_3x3()@a.z_axis)
  if new=='root':b.head=(0,0,0);b.tail=(0,0,.1)
 for child,pa in parents.items():arm.edit_bones[child].parent=arm.edit_bones[pa]
 bpy.ops.object.mode_set(mode='OBJECT')
 for old in sources:
  me=old.data.copy();me.transform(T@source_world[old.name],shape_keys=True)
  bm=bmesh.new();bm.from_mesh(me);deform=bm.verts.layers.deform.active
  if deform:
   for v in bm.verts:v[deform].clear()
  bm.to_mesh(me);bm.free();o=bpy.data.objects.new('Heist seated '+old.name,me);cat.objects.link(o);o.parent=rig
  if me.shape_keys:
   me.shape_keys.animation_data_clear()
   for key in me.shape_keys.key_blocks:key.value=0
  if old.name.startswith('Head'):o.vertex_groups.new(name='head').add(list(range(len(me.vertices))),1,'REPLACE')
  else:
   groups={g.index:g.name for g in old.vertex_groups}
   for name in mapping.values():o.vertex_groups.new(name=name)
   for v in old.data.vertices:
    for g in v.groups:
     if groups[g.group] in mapping:o.vertex_groups[mapping[groups[g.group]]].add([v.index],g.weight,'REPLACE')
  m=o.modifiers.new('Source occupant skin','ARMATURE');m.object=rig
 # Pose targets in mesh space (model faces -Y); recorded for the compatible UE bake.
 targets={'pelvis':[0,0,.47],'foot_l':[.14,-.60,.35],'foot_r':[-.14,-.60,.35],'hand_l':[.24,-.46,1.08],'hand_r':[-.24,-.46,1.08]}
 rig['seat_targets_metres']=json.dumps(targets)
 # Geometric two-segment IK, baked as ordinary editable pose-bone keys.
 def rebuild():bpy.context.view_layer.update()
 def solve(a,b,c,target,pole):
  rebuild();A=rig.pose.bones[a];B=rig.pose.bones[b];C=rig.pose.bones[c];end_rotation=C.matrix.to_quaternion();start=A.head.copy();target=Vector(target);pole=Vector(pole);delta=target-start;dist=min(delta.length,A.length+B.length-.001);axis=delta.normalized();side=(pole-start-axis*(pole-start).dot(axis)).normalized();x=(A.length*A.length-B.length*B.length+dist*dist)/(2*dist);joint=start+axis*x+side*math.sqrt(max(0,A.length*A.length-x*x))
  for p,end in [(A,joint),(B,target)]:
   m=p.matrix.copy();m=(p.vector.rotation_difference(end-p.head).to_matrix().to_4x4())@Matrix.Translation(-p.head)@m;m.translation=p.head;p.matrix=m;rebuild()
  if c.startswith('foot_'):C.matrix=Matrix.LocRotScale(target,end_rotation,Vector((1,1,1)));rebuild()
 for kind in ['Seated','Driving']:
  for p in rig.pose.bones:p.matrix_basis.identity()
  rebuild();pelvis=rig.pose.bones['pelvis'];m=pelvis.matrix.copy();m.translation=targets['pelvis'];pelvis.matrix=m;rebuild()
  for side,sign in [('l',1),('r',-1)]:
   solve('thigh_'+side,'calf_'+side,'foot_'+side,targets['foot_'+side],[sign*.2,-1,.7])
   solve('upperarm_'+side,'lowerarm_'+side,'hand_'+side,targets['hand_'+side] if kind=='Driving' else [sign*.3,-.25,.7],[sign*.6,-.1,.8])
  rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('Heist '+kind);rig.animation_data.action.use_fake_user=True
  for p in rig.pose.bones:
   p.rotation_mode='QUATERNION'
   for frame in [1,31]:p.keyframe_insert('location',frame=frame);p.keyframe_insert('rotation_quaternion',frame=frame);p.keyframe_insert('scale',frame=frame)
 rig['unreal_package']='/Game/Persona/Heists/Animations';s.frame_end=31;s.frame_set(1)
 src.data.pose_position=old_pose;bpy.data.scenes.remove(reference)
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER));print('HEIST_FINAL_SOURCES_SAVED')
