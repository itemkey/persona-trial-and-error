"""Reopened-master check restricted to the corrected repeating joins."""
import bpy,json,hashlib,runpy,math
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
report=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']()
report['source_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
audit=runpy.run_path(str(ROOT/'Scripts/audit_blender_surfaces.py'))['audit']
for name in ['LOCATION | 05 Bank','LOCATION | 06 Train Heist']:
    scene=bpy.data.scenes.new('QA | '+name);bpy.context.window.scene=scene
    objects=[o for o in bpy.data.collections[name].all_objects if o.name.startswith(('Lift well','Parking ','Road verge'))]
    for obj in objects:scene.collection.objects.link(obj)
    bpy.context.view_layer.update();result=audit(scene,True,distance=.001)
    assert not result['candidates'],result['candidates']
    report[name]={'checked_objects':len(objects),'coincident_faces':0}
    nodes=[(0,60),(60,60),(60,130)] if name.endswith('05 Bank') else [(10,7),(10,180),(160,180),(160,380),(360,380)]
    dep=bpy.context.evaluated_depsgraph_get()
    for x,y in nodes:
        for i in range(16):
            direction=Vector((math.cos(i*math.tau/16),math.sin(i*math.tau/16),0))
            assert not scene.ray_cast(dep,Vector((x,y,.05)),direction,distance=4)[0],(name,x,y,i)
    report[name]['clear_junction_probes']=len(nodes)*16
(ROOT/'.work/HeistQA/surface_joins.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('HEIST_SURFACE_JOINS_VERIFIED')
