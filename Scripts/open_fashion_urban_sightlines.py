"""Correct the first clay preview using measured first-hit visibility."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box
import organize_blender_hierarchy as hierarchy
rot=Matrix.Rotation(math.radians(-18),4,'Z');origin=Vector((-12,0,0))
def bounds(name,lo,hi):
    o=bpy.data.objects['CITY3 | '+name]
    o.location=origin+rot@Vector([(a+b)/2 for a,b in zip(lo,hi)])
    for v in o.data.vertices:
        for i in range(3):v.co[i]=(hi[i]-lo[i])/2*(1 if v.co[i]>0 else -1)
    o.data.update();o['urban_bounds']=list(lo)+list(hi)
bounds('A Front corner core',(-34.3,44,-.6),(-31.4,49.7,108))
bounds('A Rear corner core',(-34,57,-.7),(-31.1,64,116))
for name,lo,hi in [
 ('A Floor 01',(-40,55,5.2),(-28.5,66,6.3)),
 ('A Floor 03',(-39,54,19.4),(-28.5,66,20.5)),
 ('A Floor 04',(-40,54,29),(-28.4,66,30.1)),
 ('A Floor 05',(-40,54,42.5),(-28.5,66,43.6)),
 ('B Front service core',(-10.1,43.4,-.7),(-7.4,47.2,8.45)),
 ('B Rear circulation core',(-12.4,60,-.7),(-10.2,65,128)),
 ('B Lower recessed rooms',(-11.5,49,8.45),(-5.8,59,16.5)),
 ('B Low east walkway',(-11.4,60.4,5.1),(3.8,64.2,6.15)),
 ('B Upper link to C',(-8.8,47.1,15.4),(3.8,52.1,16.85)),
 ('C Inner front core',(2.0,46.3,-.7),(4.7,54.8,112))]:bounds(name,lo,hi)
clay=bpy.data.materials['CITY3 | Neutral clay'];col=bpy.data.collections['CITY3 | B Central stepped building']
lo=(-9.7,46,8.45);hi=(-7.6,51,106)
o=box('CITY3 | B Recessed upper service core',origin+rot@Vector([(a+b)/2 for a,b in zip(lo,hi)]),[b-a for a,b in zip(lo,hi)],clay,col)
o.rotation_euler.z=math.radians(-18);o['urban_group']='B';o['urban_role']='core';o['urban_bounds']=list(lo)+list(hi);o['urban_world_axes']=False;o['city_solid']=True
uv=o.data.uv_layers.new(name='UVMap')
for p in o.data.polygons:
    axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
    for li in p.loop_indices:
        co=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(co[axes[0]]/4,co[axes[1]]/4)
# Low, neutral inspection fill keeps deeper clay faces legible without fog or
# different materials. This is a diagnostic light, not the final lighting pass.
data=bpy.data.lights.new('CITY3 | Clay shadow fill','SUN');data.energy=.42;data.angle=math.radians(30);data.use_shadow=False
fill=bpy.data.objects.new(data.name,data);bpy.data.collections['CITY3 | Clay inspection light'].objects.link(fill)
fill.rotation_euler=Vector((-.15,1,-.35)).to_track_quat('-Z','Y').to_euler()
s=bpy.data.scenes['Fashion | City'];s.eevee.shadow_ray_count=2;s.frame_set(1)
hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('URBAN_SIGHTLINES_OPENED',flush=True)
