"""Balance distance extinction and indirect surface readability after preview."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City']
bpy.data.lights['CITY3 | Diffuse sky return'].energy=1.8
fog=bpy.data.materials['CITY3 | Distance extinction'].node_tree
d=fog.nodes['Depth density — clear foreground to lost skyline']
d.inputs['To Min'].default_value=.003;d.inputs['To Max'].default_value=.018
v=fog.nodes['Cold scattering without self illumination'];v.inputs['Color'].default_value=(.82,.86,.92,1)
bpy.data.materials['CITY3 | Cold white city source'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=36
s.eevee.taa_render_samples=128
s.frame_set(1);hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('EXTINCTION_AND_READABILITY_BALANCED',flush=True)
