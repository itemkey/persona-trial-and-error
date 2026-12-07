import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/ControllableShadow';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;bpy.context.view_layer.update();items=[]
for o in bpy.data.objects:
    if not o.name.startswith('FH ITEM2'):continue
    d={'name':o.name,'matrix':[list(row) for row in o.matrix_world],'render':not o.hide_render,'shadow':o.visible_shadow}
    if o.type=='MESH':
        d['verts']=[list(o.matrix_world@v.co) for v in o.data.vertices];d['local']=[list(v.co) for v in o.data.vertices];d['uv']=[list(x.uv) for x in o.data.uv_layers.active.data] if o.data.uv_layers.active else None
        d['materials']=[x.material.name for x in o.material_slots if x.material]
        if o.data.shape_keys:d['keys']={'users':o.data.shape_keys.users,'names':[k.name for k in o.data.shape_keys.key_blocks],'values':[k.value for k in o.data.shape_keys.key_blocks],'action':o.data.shape_keys.animation_data.action.name if o.data.shape_keys.animation_data and o.data.shape_keys.animation_data.action else None}
        if o.active_material:d['textures']=[{'name':n.name,'image':n.image.name if n.image else None,'path':n.image.filepath if n.image else None,'start':n.image_user.frame_start,'duration':n.image_user.frame_duration,'offset':n.image_user.frame_offset,'refresh':n.image_user.use_auto_refresh} for n in o.active_material.node_tree.nodes if n.type=='TEX_IMAGE']
    items.append(d)
source=bpy.data.objects['FH ITEM2 | Filmed character — right foreground']
report={'scene':s.name,'frame':s.frame_current,'objects':items,'architecture':geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects),'camera':camera_snapshot(s.camera),'hub':camera_snapshot(bpy.data.objects['HUB.01 | Room']),'source':geometry_snapshot([source])}
(OUT/'before.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'scene':report['scene'],'frame':report['frame'],'objects':items},ensure_ascii=False),flush=True)
