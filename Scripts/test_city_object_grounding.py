import bpy,time,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Grounding';s=bpy.context.scene;s.frame_set(518)
col=bpy.data.collections['CITY3 | Atmosphere and lighting']
fill=bpy.data.objects['CITY3 | Forecourt soft return'];fill.location=(-4,-1,3.8);fill.rotation_euler=(Vector((1,3,.8))-fill.location).to_track_quat('-Z','Y').to_euler();fill.data.energy=2400;fill.data.size=1;fill.data.size_y=1.4
s.render.resolution_percentage=75
mat=bpy.data.materials.new('TEST neutral');mat.diffuse_color=(.3,.3,.3,1);mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.3,.3,.3,1)
tests=[]
for loc,kind in [((.2,2,.4),'SPHERE'),((-.6,3,.4),'CUBE')]:
    if kind=='SPHERE':bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=.4,location=loc)
    else:bpy.ops.mesh.primitive_cube_add(size=.8,location=loc)
    o=bpy.context.object;tests.append(o)
    for c in list(o.users_collection):c.objects.unlink(o)
    col.objects.link(o);o.data.materials.append(mat)
for label in ['test_shadows_on','test_shadows_off']:
    if label.endswith('off'):
        for o in tests+[bpy.data.objects['FH ITEM2 | Filmed character — right foreground']]:o.visible_shadow=False
    s.render.filepath=str(OUT/(label+'.png'));t=time.perf_counter();bpy.ops.render.render(write_still=True);print(label,time.perf_counter()-t,flush=True)
print('TEST_ONLY_NOT_SAVED',flush=True)
