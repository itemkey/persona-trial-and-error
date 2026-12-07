"""Read-only camera-space architectural visibility, rather than object counts."""
import bpy,json,collections,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
cam=s.camera;origin=cam.matrix_world.translation;rotation=cam.matrix_world.to_quaternion()
vs=[];fs=[];owners=[]
for o in bpy.data.collections['CITY3 | Urban blockout'].all_objects:
    first=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices)
    for p in o.data.polygons:fs.append(tuple(first+i for i in p.vertices));owners.append(o)
bvh=BVHTree.FromPolygons(vs,fs)
group=collections.Counter();objects=collections.Counter();depth=collections.defaultdict(list);rows=[]
for j in range(80):
    row=[]
    for i in range(144):
        u=(i+.5)/144;v=(j+.5)/80
        d=(rotation@Vector(((u-.5)*36/cam.data.lens,(.5-v)*36/cam.data.lens*1080/1920,-1))).normalized()
        loc,n,idx,dist=bvh.ray_cast(origin,d,1000)
        name=owners[idx].get('urban_group') if idx is not None else 'SKY';row.append(name)
        if u<.56 and v<.8:
            group[name]+=1
            if idx is not None:objects[owners[idx].name]+=1;depth[name].append(round(dist,2))
    rows.append(row)
report={'groups_in_city_region':group,'dominant_visible_objects':objects.most_common(18),'depth_ranges':{k:[min(v),max(v)] for k,v in depth.items()},'mask':rows}
out=Path(__file__).resolve().parents[1]/'Artifacts/FashionUrbanBlockout/visibility.json';out.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='mask'},indent=2),flush=True)
for u,v in [(.23,.22),(.27,.25),(.28,.42),(.24,.60),(.49,.23),(.51,.42),(.52,.6)]:
    d=(rotation@Vector(((u-.5)*36/cam.data.lens,(.5-v)*36/cam.data.lens*1080/1920,-1))).normalized();hits=[]
    for o in bpy.data.collections['CITY3 | Urban blockout'].all_objects:
        inv=o.matrix_world.inverted();hit,p,n,fi=o.ray_cast(inv@origin,inv.to_3x3()@d)
        if hit:hits.append((round((o.matrix_world@p-origin).length,1),o.name))
    print('OPENING_RAY',u,v,sorted(hits)[:5],flush=True)
