import bpy,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
report={'scene':s.name,'camera':camera_snapshot(s.camera),'hub':camera_snapshot(bpy.data.objects['HUB.01 | Room']), 'architecture':geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects),'frame_range':[s.frame_start,s.frame_end],'fps':[s.render.fps,s.render.fps_base]}
report['camera_location']=list(s.camera.matrix_world.translation)
report['city_objects']=[{'name':o.name,'type':o.type,'loc':list(o.matrix_world.translation),'dims':list(o.dimensions),'bounds':[list(o.matrix_world@Vector(v)) for v in o.bound_box] if o.type=='MESH' else [],'materials':[m.name if m else None for m in o.data.materials] if o.type=='MESH' else []} for o in bpy.data.collections['LOCATION | Fashion City'].all_objects if any(k in o.name.lower() for k in ['wall','foreground','floor','ground','future person','bounded','camera'])]
report['render']={'engine':s.render.engine,'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage], 'camera':s.camera.name}
(OUT/'baseline.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='architecture'},ensure_ascii=False),flush=True)
