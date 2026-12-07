"""Resolve child elbow poles in the newly keyed hand space and close quaternion seams."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,math,json
from mathutils import Matrix,Vector,Quaternion
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk';sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import curves
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;report={}
for letter in 'ABCDEFG':
    rig=bpy.data.objects['FH Angel '+letter+' | Rig'];st=next(t for t in rig.animation_data.nla_tracks if not t.mute).strips[0];a=st.action
    fcs={(fc.data_path,fc.array_index):fc for fc in curves(a)};period=int(bpy.data.objects['FH Angel '+letter+' | Path']['cycle_frames'])
    def basis(bone,t):
        prefix='pose.bones["'+bone+'"]';loc=Vector([fcs[(prefix+'.location',i)].evaluate(t) if (prefix+'.location',i) in fcs else 0 for i in range(3)])
        q=Quaternion([fcs[(prefix+'.rotation_quaternion',i)].evaluate(t) if (prefix+'.rotation_quaternion',i) in fcs else int(i==0) for i in range(4)]);q.normalize()
        return Matrix.LocRotScale(loc,q,Vector((1,1,1)))
    def pose(bone,t):
        b=rig.data.bones[bone]
        if b.parent:return pose(b.parent.name,t)@b.parent.matrix_local.inverted()@b.matrix_local@basis(bone,t)
        return b.matrix_local@basis(bone,t)
    # Let the rounded hands continue the relaxed forearm instead of remaining
    # cocked in their T-pose orientation, which reads as clenched raised fists.
    for side,sign in [('L',1),('R',-1)]:
        hand=rig.data.bones['Bone.014.'+side];finger=rig.data.bones['Bone.012.'+side];prefix='pose.bones["'+hand.name+'"]';values=[]
        l1=rig.data.bones['Bone.009.'+side].length;l2=rig.data.bones['Bone.010.'+side].length
        for f in range(1,period+2):
            shoulder=pose('Bone.009.'+side,f).translation;wrist=pose(hand.name,f).translation;d=wrist-shoulder;distance=d.length;d.normalize()
            along=(l1*l1+distance*distance-l2*l2)/(2*distance)
            pole=Vector((sign*.16,.75,-.9));perp=(pole-d*pole.dot(d)).normalized()
            elbow=shoulder+d*along+perp*math.sqrt(max(0,l1*l1-along*along))
            direction=(wrist-elbow).normalized();rest_direction=(finger.tail_local-finger.head_local).normalized()
            q=rest_direction.rotation_difference(direction)@hand.matrix_local.to_quaternion()
            desired=q.to_matrix().to_4x4();desired.translation=wrist
            local=(pose(hand.parent.name,f)@hand.parent.matrix_local.inverted()@hand.matrix_local).inverted()@desired
            values.append(local.to_quaternion())
        for f,q in enumerate(values):
            for i,x in enumerate(q):fcs[(prefix+'.rotation_quaternion',i)].keyframe_points[f].co.y=x
        for i in range(4):fcs[(prefix+'.rotation_quaternion',i)].update()
    for side,sign in [('L',1),('R',-1)]:
        bone=rig.data.bones['Bone.013.'+side];prefix='pose.bones["'+bone.name+'"]';values=[]
        for f in range(1,period+2):
            shoulder=pose('Bone.009.'+side,f).translation
            desired=bone.matrix_local.copy();desired.translation=shoulder+Vector((sign*.16,.75,-.9))
            m=(pose(bone.parent.name,f)@bone.parent.matrix_local.inverted()@bone.matrix_local).inverted()@desired
            values.append((m.translation,m.to_quaternion()))
        for f,(loc,q) in enumerate(values):
            for kind,value in [('location',loc),('rotation_quaternion',q)]:
                for i,x in enumerate(value):fcs[(prefix+'.'+kind,i)].keyframe_points[f].co.y=x
    # Keep quaternion representations in a continuous hemisphere before joining cycles.
    names={fc.data_path for fc in curves(a) if fc.data_path.endswith('rotation_quaternion')}
    for name in names:
        prev=None
        for f in range(period+1):
            q=Quaternion([fcs[(name,i)].keyframe_points[f].co.y for i in range(4)])
            if prev is not None and prev.dot(q)<0:q.negate()
            for i in range(4):fcs[(name,i)].keyframe_points[f].co.y=q[i]
            prev=q
    differences=sorted([(abs(fc.keyframe_points[-1].co.y-fc.keyframe_points[0].co.y),fc.data_path,fc.array_index) for fc in curves(a)],reverse=True)
    report[letter]=differences[:6]
    # Small recorded end/start offsets are distributed over the cycle, with zero end slope.
    for fc in curves(a):
        delta=fc.keyframe_points[-1].co.y-fc.keyframe_points[0].co.y
        for k in fc.keyframe_points:
            t=(k.co.x-1)/period;smooth=t*t*(3-2*t);k.co.y-=delta*smooth;k.interpolation='LINEAR'
        fc.update()
s.frame_set(1);bpy.context.view_layer.update();hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
(OUT/'loop_correction.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('CALM_CONTROLS_SETTLED '+json.dumps(report),flush=True)
