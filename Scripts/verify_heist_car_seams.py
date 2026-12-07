"""Read-only visibility review of the remaining two source-car candidates."""
import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];s=bpy.data.scenes['Library | Heist sedan'];bpy.context.window.scene=s
def enable(layer):
 layer.exclude=False
 for child in layer.children:enable(child)
enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get()
data=json.loads((ROOT/'.work/HeistQA/final_sources.json').read_text(encoding='utf8'));findings=[]
views=[(.45,y,1.18) for y in [-.4,.4]]+[(-.65,y,1.18) for y in [-.4,.4]]+[(x,y,1.65) for x in [-4,4] for y in [-3,3]]
for candidate in data['car_surface_candidates']:
 obj=bpy.data.objects[candidate['a']];mesh=obj.evaluated_get(dep).to_mesh();a=mesh.polygons[candidate['face_a']];b=mesh.polygons[candidate['face_b']]
 review=dict(candidate);review['shared_vertices']=list(set(a.vertices)&set(b.vertices));review['visible_from']=[]
 target=Vector(candidate['point'])
 for eye in views:
  eye=Vector(eye);delta=target-eye;hit,at,normal,face,object,matrix=s.ray_cast(dep,eye,delta.normalized(),distance=delta.length+.002)
  if hit and (at-eye).length>=delta.length-.003:review['visible_from'].append(list(eye))
 findings.append(review);obj.evaluated_get(dep).to_mesh_clear()
(ROOT/'.work/HeistQA/car_seams.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2),encoding='utf8');print('HEIST_CAR_SEAMS_REVIEW',[(r['shared_vertices'],len(r['visible_from'])) for r in findings])
