"""Route obstruction and sole grounding probes, called on the staged or saved scene."""
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2'
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
ground=bpy.data.objects['CITY3 | GROUND Continuous city ground']
obstacles=[]
for o in bpy.data.collections['CITY3 | Urban blockout'].all_objects:
    if o.type!='MESH' or o==ground:continue
    verts=[o.matrix_world@v.co for v in o.data.vertices]
    bmin=Vector([min(v[i] for v in verts) for i in range(3)]);bmax=Vector([max(v[i] for v in verts) for i in range(3)])
    obstacles.append((o.name,bmin,bmax,BVHTree.FromPolygons(verts,[list(p.vertices) for p in o.data.polygons])))
hits=[];soles={};motions={}
for frame in [1,18,35,101,201,301,401,501,600]:
    s.frame_set(frame);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    for letter in 'ABCDEFG':
        path=bpy.data.objects['FH Angel '+letter+' | Path'];pos=path.matrix_world.translation
        motions.setdefault(letter,[]).append([frame,*list(pos)])
        for z in [.35,1.,1.6]:
            p=Vector((pos.x,pos.y,z))
            for name,lo,hi,bvh in obstacles:
                if any(p[i]<lo[i]-.35 or p[i]>hi[i]+.35 for i in range(3)):continue
                closest,normal,index,distance=bvh.find_nearest(p)
                if closest is not None and ((p-closest).dot(normal)<-.001 or distance<.3):hits.append([letter,frame,name,z,round(distance,3)])
        if frame in [1,18,35]:
            body=bpy.data.objects['FH Angel '+letter+' | Body'];ev=body.evaluated_get(deps);mesh=ev.to_mesh()
            bottom=min((ev.matrix_world@v.co).z for v in mesh.vertices);ev.to_mesh_clear()
            soles.setdefault(letter,[]).append([frame,bottom])
report={'route_obstructions':hits,'sole_minimum_z':soles,'root_motion':motions}
(OUT/'walking_routes.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('WALKING_ROUTE_PROBES '+json.dumps({'obstructions':hits,'soles':soles}),flush=True)
s.frame_set(1)
