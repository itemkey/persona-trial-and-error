"""Shorten occluding building returns without removing the occupied building volumes."""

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
for name,lo,hi in [
 ('A West solid wing',(-66,42,-.8),(-40,64,118)),
 ('A Street side return',(-42,65,-.6),(-38.5,70,95)),
 ('D West attached wing',(-75,96,-.8),(-65,107,131)),
 ('D Elevated west extension',(-67,104,31.9),(-54,121,36.4)),
 ('F West long building',(-119,162,-.8),(-107,185,157)),
 ('F Setback occupied floors',(-96,196,32),(-86,207.8,52)),
 ('G Deep eastern edge',(-37,183,-.7),(-32,207,195))]:
    o=bpy.data.objects['CITY3 | '+name];o.location=origin+rot@Vector([(a+b)/2 for a,b in zip(lo,hi)])
    for v in o.data.vertices:
        for i in range(3):v.co[i]=(hi[i]-lo[i])/2*(1 if v.co[i]>0 else -1)
    o.data.update();o['urban_bounds']=list(lo)+list(hi)
hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('FOUR_DEPTH_BANDS_READY',flush=True)
