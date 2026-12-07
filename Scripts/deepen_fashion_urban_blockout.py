"""Open a continuous view through districts, based on occlusion ray measurements."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
rot=Matrix.Rotation(math.radians(-18),4,'Z');origin=Vector((-12,0,0))
def bounds(o,lo,hi):
    if isinstance(o,str):o=bpy.data.objects['CITY3 | '+o]
    o.location=origin+rot@Vector([(a+b)/2 for a,b in zip(lo,hi)])
    for v in o.data.vertices:
        for i in range(3):v.co[i]=(hi[i]-lo[i])/2*(1 if v.co[i]>0 else -1)
    o.data.update();o['urban_bounds']=list(lo)+list(hi)
for o in bpy.data.collections['CITY3 | A West multilevel wing'].objects:
    v=list(o['urban_bounds']);lo=v[:3];hi=v[3:];lo[0]-=5
    if o['urban_role']!='bridge' and 'Lower link back wall' not in o.name:hi[0]-=5
    bounds(o,lo,hi)
for name,lo,hi in [
 ('D West attached wing',(-75,96,-.8),(-65,115,131)),
 ('D Elevated west extension',(-67,114,31.9),(-54,131,36.4)),
 ('B Lower recessed rooms',(-11.5,49,8.45),(-7.4,56,16.5)),
 ('B Middle occupied corner',(-9.6,46.7,17.75),(-6.8,57.8,27.4)),
 ('B Floor 01',(-12.8,42.5,7.2),(-5.7,65.5,8.45)),
 ('B Floor 02',(-12.8,44.8,16.5),(-6.2,65.5,17.75))]:bounds(name,lo,hi)
s=bpy.data.scenes['Fashion | City'];s.frame_set(1)
hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('URBAN_DEPTH_CORRECTED',flush=True)
