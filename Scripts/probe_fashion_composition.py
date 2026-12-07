import bpy,json
from mathutils import Vector
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
cam=s.camera;origin=cam.matrix_world.translation
for u,v in [(.26,.15),(.26,.25),(.26,.35),(.20,.2),(.51,.31),(.52,.47)]:
    d=(cam.matrix_world.to_quaternion()@Vector(((u-.5)*36/18,(.5-v)*36/18*1080/1920,-1))).normalized()
    hits=[]
    for o in bpy.data.collections['CITY | 01 Composition'].all_objects:
        inv=o.matrix_world.inverted();hit,p,n,fi=o.ray_cast(inv@origin,inv.to_3x3()@d)
        if hit:hits.append((round((o.matrix_world@p-origin).length,2),o.name))
    print(u,v,sorted(hits)[:6])
