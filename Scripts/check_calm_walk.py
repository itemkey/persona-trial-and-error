import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk';sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import original_snapshot,digest_mesh,curves
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City';s.frame_set(1);bpy.context.view_layer.update();b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture'];assert camera_snapshot(s.camera)==b['camera']
current=original_snapshot(b['unrelated'].keys());diff=[name for name in current if current[name]!=b['unrelated'][name]];assert not diff,diff[:20]
people=bpy.data.collections['FH | Ангелы'];assert {o.name:digest_mesh(o.data) for o in people.all_objects if o.type=='MESH'}==b['meshes']
bones={o.name:[(bo.name,list(bo.head_local),list(bo.tail_local),bo.parent.name if bo.parent else None) for bo in o.data.bones] for o in people.all_objects if o.type=='ARMATURE'}
assert json.loads(json.dumps(bones))==b['bones']
report={'hierarchy':hierarchy.check(),'architecture_camera_meshes_and_rest_rigs_preserved':True,'unrelated_objects_unchanged':len(current),'actors':{}}
for letter in 'ABCDEFG':
    rig=bpy.data.objects['FH Angel '+letter+' | Rig'];path=bpy.data.objects['FH Angel '+letter+' | Path'];tracks=list(rig.animation_data.nla_tracks)
    assert len([t for t in tracks if not t.mute])==1
    active=next(t for t in tracks if not t.mute).strips[0];assert 'Calm relaxed walk' in active.action.name and any(t.mute and 'ARCHIVE' in t.name for t in tracks)
    assert active.frame_start<=1 and active.frame_end>=600
    assert not any(o!=rig and o.animation_data and any(st.action==active.action for tr in o.animation_data.nla_tracks for st in tr.strips) for o in bpy.data.objects)
    assert list(path.rotation_euler)==b['routes'][letter]['rotation']
    assert all(abs(path.location[i]-b['routes'][letter]['start'][i])<1e-5 for i in [0,1])
    max_loop=max(abs(fc.evaluate(active.action_frame_start)-fc.evaluate(active.action_frame_end)) for fc in curves(active.action))
    report['actors'][letter]={'speed':path['speed_m_s'],'period':path['cycle_frames'],'archived_original':True,'loop_channel_error':max_loop,'soles':[],'support_knee_degrees':[]}
max_period=max(int(bpy.data.objects['FH Angel '+letter+' | Path']['cycle_frames']) for letter in 'ABCDEFG')
for frame in range(1,max_period+1,3):
    s.frame_set(frame);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    for letter in 'ABCDEFG':
        rig=bpy.data.objects['FH Angel '+letter+' | Rig'];body=bpy.data.objects['FH Angel '+letter+' | Body']
        ev=body.evaluated_get(deps);mesh=ev.to_mesh();bottom=min((ev.matrix_world@v.co).z for v in mesh.vertices);ev.to_mesh_clear()
        report['actors'][letter]['soles'].append(bottom)
        side=min(['L','R'],key=lambda side:rig.pose.bones['Bone.002.'+side].tail.z)
        thigh=rig.pose.bones['Bone.001.'+side];shin=rig.pose.bones['Bone.002.'+side]
        u=thigh.head-thigh.tail;v=shin.tail-shin.head
        bend=180-math.degrees(u.angle(v));report['actors'][letter]['support_knee_degrees'].append(bend)
for actor in report['actors'].values():
    a=actor.pop('soles');actor['sole_minmax_m']=[min(a),max(a)]
    a=actor.pop('support_knee_degrees');actor['support_knee_minmax_mean_deg']=[min(a),max(a),sum(a)/len(a)]
    assert actor['sole_minmax_m'][0]>-.005 and actor['sole_minmax_m'][1]<.025,actor
    assert actor['loop_channel_error']<.05,actor
s.frame_set(1)
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('CALM_GAIT_CHECK '+json.dumps(report,ensure_ascii=False),flush=True)
