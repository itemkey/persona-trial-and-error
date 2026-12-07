"""Snapshot/check existing character geometry, rig structure and recorded walk clips."""
import bpy,sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2'
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import curves,digest_mesh
state={}
for letter in 'ABCDEFG':
    col=bpy.data.collections['FH Angel '+letter]
    meshes={o.name:digest_mesh(o.data) for o in col.all_objects if o.type=='MESH'}
    rig=bpy.data.objects['FH Angel '+letter+' | Rig']
    actions={}
    for track in rig.animation_data.nla_tracks:
        for strip in track.strips:
            a=strip.action
            values=[(fc.data_path,fc.array_index,[(list(k.co),k.interpolation) for k in fc.keyframe_points]) for fc in curves(a)]
            actions[a.name]={'hash':hashlib.sha256(json.dumps(values).encode()).hexdigest(),'range':[strip.frame_start,strip.frame_end,strip.repeat]}
    state[letter]={'meshes':meshes,'actions':actions,'bones':[(b.name,list(b.head_local),list(b.tail_local),b.parent.name if b.parent else None) for b in rig.data.bones]}
state=json.loads(json.dumps(state))
target=OUT/'character_preservation.json'
if '--capture' in sys.argv:
    assert not target.exists(),'Character baseline already exists'
    target.write_text(json.dumps(state,indent=2),encoding='utf-8');print('CHARACTER_BASELINE_CAPTURED',flush=True)
else:
    assert state==json.loads(target.read_text(encoding='utf-8')),'Character mesh, bones or recorded walk changed'
    print('ALL_SEVEN_CHARACTER_MESHES_RIGS_AND_RECORDED_WALKS_UNCHANGED',flush=True)
