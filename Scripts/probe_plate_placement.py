import bpy,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
for o in bpy.data.collections['CITY3 | Urban blockout'].all_objects:
    if 'F0 ' in o.name:print(o.name,'bbox', [list(o.matrix_world@Vector(v)) for v in o.bound_box],flush=True)
cam=s.camera;orig=cam.matrix_world.translation;deps=bpy.context.evaluated_depsgraph_get()
for uv in [(.72,.75),(.72,.4),(.7,.03),(.65,.5)]:
    d=cam.matrix_world.to_3x3()@Vector(((uv[0]-.5)*1.8,(uv[1]-.5)*1.0125,-1));d.normalize()
    pos=orig.copy()
    for _ in range(3):
        hit,loc,n,idx,o,m=s.ray_cast(deps,pos,d)
        if not hit:break
        print('RAY',uv,o.name,list(loc),list(n),float((loc-orig).length),flush=True)
        pos=loc+d*.01
