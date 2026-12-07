"""Correct deep soffits identified by camera-ray probes; retain supported spans."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City']
def bounds(name,axis,lo,hi):
    o=bpy.data.objects['CITY2 | '+name];o.location[axis]=(lo+hi)/2
    for v in o.data.vertices:v.co[axis]=(hi-lo)/2*(1 if v.co[axis]>0 else -1)
    o.data.update()
bounds('Upper left crossing',2,54,59)
bounds('Upper left crossing',1,51,62)
bounds('Court one high spanning volume',2,90,98)
bounds('Upper right crossing',2,29,34)
bounds('Upper right crossing',1,44,53)
bounds('Left lower inhabited volume',2,16.5,21.2)
bounds('Left lower inhabited volume',1,55,66)
s.eevee.taa_render_samples=80
s.frame_set(1)
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('DEEP_OPENINGS_COMPLETE',flush=True)
