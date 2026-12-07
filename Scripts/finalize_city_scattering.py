"""Apply corrections verified against the author's camera, preserving all surfaces."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City']
s.eevee.use_volumetric_shadows=False
s.eevee.shadow_ray_count=3;s.eevee.shadow_step_count=8
for o in bpy.data.collections['CITY3 | Atmosphere and lighting'].objects:
    if o.type=='LIGHT' and o.data.type=='AREA':
        o.data.volume_factor=.7;o.data.use_shadow=True;o.data.use_shadow_jitter=True
bpy.data.materials['CITY3 | Distance extinction'].node_tree.nodes['Cold scattering without self illumination'].inputs['Anisotropy'].default_value=.1
ground=bpy.data.materials['CITY3 | Dark quiet ground'].node_tree.nodes['Principled BSDF']
ground.inputs['Specular IOR Level'].default_value=.16;ground.inputs['Roughness'].default_value=.4
s.render.dither_intensity=1
s.frame_set(1);hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('FINAL_SCATTERING_AND_TEMPORAL_SHADOW_SAMPLING_SAVED',flush=True)
