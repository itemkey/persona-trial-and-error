import bpy, json
from pathlib import Path
from mathutils import Vector
OUT=Path(__file__).resolve().parents[1]/'Artifacts/FashionRebuild'
s=bpy.data.scenes['Fashion | City']
bpy.context.window.scene=s
s.frame_set(1)
bpy.context.view_layer.update()
def obj(o):
    return {'name':o.name,'type':o.type,'data':o.data.name if o.data else None,'parent':o.parent.name if o.parent else None,'location':list(o.location),'world_location':list(o.matrix_world.translation),'dimensions':list(o.dimensions),'rotation':list(o.rotation_euler),'hidden':o.hide_render,'materials':[m.name for m in o.data.materials if m] if o.type=='MESH' else []}
r={'scene':s.name,'camera':obj(s.camera),'camera_settings':{'lens':s.camera.data.lens,'shift_y':s.camera.data.shift_y,'shift_x':s.camera.data.shift_x},'engine':s.render.engine,'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],'frame':s.frame_current,'world':s.world.name,'collections':{c.name:len(c.all_objects) for c in bpy.data.collections if c.name.startswith(('FH','CITY','LOCATION | Fashion'))},'objects':[obj(o) for o in s.objects if o.type!='MESH' or not o.name.startswith('FH Angel')],'compositor':[{'name':n.name,'type':n.type} for n in s.compositing_node_group.nodes] if s.compositing_node_group else []}
(OUT/'existing_scene.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print('INSPECTION',json.dumps({k:v for k,v in r.items() if k not in ['objects']},ensure_ascii=False))
