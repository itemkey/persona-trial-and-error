"""Observed first-preview corrections; architecture and camera remain untouched."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City']
d=bpy.data.materials['CITY3 | Distance extinction'].node_tree.nodes['Depth density — clear foreground to lost skyline']
d.inputs['To Min'].default_value=.002;d.inputs['To Max'].default_value=.014
for o in bpy.data.collections['CITY3 | Atmosphere and lighting'].objects:
    if o.type=='LIGHT' and o.data.type=='AREA':
        o.data.specular_factor=.025 if o['source_mesh']=='Cube.019' else .4
ground=bpy.data.materials['CITY3 | Dark quiet ground'].node_tree.nodes['Principled BSDF']
ground.inputs['Roughness'].default_value=.36;ground.inputs['Specular IOR Level'].default_value=.22
data=bpy.data.lights.new('CITY3 | Diffuse sky return','SUN');data.energy=.32;data.color=(.83,.91,1)
data.angle=.6;data.use_shadow=False;data.specular_factor=0;data.volume_factor=0
o=bpy.data.objects.new(data.name,data);bpy.data.collections['CITY3 | Atmosphere and lighting'].objects.link(o)
o.rotation_euler=Vector((-.418,.908,-.3)).to_track_quat('-Z','Y').to_euler()
o['purpose']='Weak diffuse ambient return for stylized surfaces only; no volumetric contribution and no floor highlight'
s.compositing_node_group.nodes.get('Hue/Saturation/Value').inputs['Saturation'].default_value=.5
s.frame_set(1);hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('ATMOSPHERE_FOREGROUND_AND_REFLECTION_CORRECTED',flush=True)
