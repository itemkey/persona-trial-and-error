import bpy,sys,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionHazeBloom';OUT.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
bpy.context.window.scene=bpy.data.scenes['01 | HUB'];bpy.context.view_layer.update()
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
current=geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)
old=json.loads((ROOT/'Artifacts/FashionLightTransport/baseline.json').read_text(encoding='utf-8'))
report={'changed_author_geometry':[k for k in current if current[k]!=old['city_geometry'].get(k)],'camera':camera_snapshot(s.camera),'lights':[],'angels':[],'fog':[]}
for ob in bpy.data.collections['CITY3 | Atmosphere and lighting'].all_objects:
    if ob.type=='LIGHT':report['lights'].append({'name':ob.name,'position':list(ob.location),'rotation':list(ob.rotation_euler),'energy':ob.data.energy,'diffuse':ob.data.diffuse_factor,'volume':ob.data.volume_factor,'shadow':ob.data.use_shadow})
for ob in bpy.data.collections['FH | Ангелы'].all_objects:
    if ob.type=='MESH':
        report['angels'].append({'name':ob.name,'position':list(ob.matrix_world.translation),'depth':(ob.matrix_world.translation-s.camera.matrix_world.translation).length,'mats':[{'name':m.name,'surface_render_method':m.surface_render_method,'nodes':[(n.name,n.type) for n in m.node_tree.nodes]} for m in ob.data.materials]})
for n in bpy.data.materials['CITY3 | Distance extinction'].node_tree.nodes:
    report['fog'].append({'node':n.name,'type':n.type,'values':{i.name:str(i.default_value) for i in n.inputs if hasattr(i,'default_value')}})
report['compositor']=[{'name':n.name,'type':n.type,'values':{i.name:str(i.default_value) for i in n.inputs if hasattr(i,'default_value')}} for n in s.compositing_node_group.nodes]
(OUT/'inspection.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
