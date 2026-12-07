import bpy,json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2';OUT.mkdir(exist_ok=True,parents=True)
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
c=bpy.data.collections['FH | Ангелы']
c.hide_render=False
for child in c.children:child.hide_render=False
def enable(lc,under=False):
    under=under or lc.collection==c
    if under:lc.exclude=False
    for child in lc.children:enable(child,under)
enable(s.view_layers[0].layer_collection)
report={'collection_flags':{},'characters':[]}
def visit(c):
    report['collection_flags'][c.name]=[c.hide_render,c.hide_viewport]
    for child in c.children:visit(child)
visit(c)
for child in c.children:
    obs=list(child.all_objects);entry={'collection':child.name,'objects':[],'frames':{}}
    for o in obs:
        if o.type in ['EMPTY','ARMATURE']:
            ad=o.animation_data
            entry['objects'].append({'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'location':list(o.location),'scale':list(o.scale),'hide':o.hide_render,'action':ad.action.name if ad and ad.action else None,'nla':[(t.name,[(st.action.name,st.frame_start,st.frame_end,st.repeat) for st in t.strips]) for t in ad.nla_tracks] if ad else []})
    for frame in [1,300,600]:
        s.frame_set(frame);bpy.context.view_layer.update()
        roots=[o for o in obs if o.parent is None]
        entry['frames'][frame]=[{'name':o.name,'world':list(o.matrix_world.translation),'camera_uvz':list(world_to_camera_view(s,s.camera,o.matrix_world.translation))} for o in roots]
    report['characters'].append(entry)
(OUT/'angels_inspection.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
