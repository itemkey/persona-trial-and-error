import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk';OUT.mkdir(parents=True,exist_ok=True)
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
r={'walkers':[],'rig':[],'samples':[]}
for letter in 'ABCDEFG':
    ob=bpy.data.objects['FH Angel '+letter+' | Rig'];path=bpy.data.objects['FH Angel '+letter+' | Path']
    r['walkers'].append({'name':ob.name,'scale':list(ob.scale),'path_scale':list(path.scale),'path_location':list(path.location),'props':dict(path.items()),'rig_location':list(ob.location),'nla':[{'track':t.name,'strips':[{'name':st.name,'action':st.action.name,'users':st.action.users,'frame_start':st.frame_start,'frame_end':st.frame_end,'action_frame_start':st.action_frame_start,'action_frame_end':st.action_frame_end,'repeat':st.repeat,'scale':st.scale} for st in t.strips]} for t in ob.animation_data.nla_tracks]})
ob=bpy.data.objects['FH Angel A | Rig']
for pb in ob.pose.bones:
    r['rig'].append({'name':pb.name,'parent':pb.parent.name if pb.parent else None,'head':list(pb.bone.head_local),'tail':list(pb.bone.tail_local),'pose_head':list(pb.head),'pose_tail':list(pb.tail),'location':list(pb.location),'rotation':list(pb.rotation_euler),'constraints':[{'type':c.type,'name':c.name,**{k:getattr(c,k) for k in ['chain_count','subtarget','pole_subtarget','pole_angle','influence','use_stretch'] if hasattr(c,k)}} for c in pb.constraints]})
for f in [1,7,14,21,28,35,42]:
    s.frame_set(f);bpy.context.view_layer.update()
    r['samples'].append({'frame':f,'bones':{p.name:{'head':list(p.head),'tail':list(p.tail),'world_head':list(ob.matrix_world@p.head),'world_tail':list(ob.matrix_world@p.tail)} for p in ob.pose.bones if p.name in ['Bone.005','Bone.001.L','Bone.002.L','Bone.001.R','Bone.002.R','Bone.006.L','Bone.006.R','Bone.008.L','Bone.008.R','Bone.009.L','Bone.009.R','Bone.014.L','Bone.014.R']}})
(OUT/'inspection.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,default=list),encoding='utf-8')
print('GAIT_INSPECTION_SAVED',flush=True)
