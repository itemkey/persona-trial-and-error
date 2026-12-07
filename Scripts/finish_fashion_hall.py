"""Finish the verified set with local path and lighting corrections."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import curves
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | Hall'];bpy.context.window.scene=s
for letter,start,direction in [('A',(-1,7),(.12,1)),('B',(-2,22),(-.8,-.5))]:
    root=bpy.data.objects['FH Angel '+letter+' | Path']
    length=math.hypot(*direction);dx,dy=[v/length for v in direction]
    root.rotation_euler.z=math.atan2(dx,-dy)
    for f in curves(root.animation_data.action):
        if f.data_path=='location' and f.array_index<2:
            for key in f.keyframe_points:
                key.co.y=start[f.array_index]+(dx,dy)[f.array_index]*root['speed_m_s']*(key.co.x-1)/30
    root['route_start']=list(start);root['route_direction']=[dx,dy]
fog=bpy.data.materials['FH | Depth haze'].node_tree.nodes
next(n for n in fog if n.type=='PRINCIPLED_VOLUME').inputs['Density'].default_value=.035
fill=bpy.data.objects['FH | Gentle foreground fill'].data
fill.size=3;fill.size_y=4;fill.use_shadow=False;fill.energy=1800
bpy.data.objects['FH | Ceiling bounce'].data.use_shadow=False
bpy.data.materials['FH | White light slits'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=7
s['fashion_first_refinement']=True
s.frame_set(1)
hierarchy.organize()
for vl in bpy.data.scenes[hierarchy.SCENE].view_layers:
    vl.layer_collection.children[hierarchy.PROJECT].children['02 | Персонажи'].children['ANGEL'].exclude=True
t=bpy.data.texts.get('Fashion | Finish source.py') or bpy.data.texts.new('Fashion | Finish source.py')
t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('FASHION_FINISH_OK',flush=True)
