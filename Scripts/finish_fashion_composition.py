"""Targeted corrections observed in the first atmospheric preview."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box,curves
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
assert not s.get('composition_opening_finish')
def bounds(name,axis,lo,hi):
    o=bpy.data.objects['CITY2 | '+name];o.location[axis]=(lo+hi)/2
    for v in o.data.vertices:v.co[axis]=(hi-lo)/2*(1 if v.co[axis]>0 else -1)
    o.data.update()
bounds('Central load-bearing pier',0,-17,-5.333333)
bounds('Left load-bearing pier',0,-59,-48)
bounds('Left load-bearing pier',1,47,64)
bounds('Upper left crossing',0,-50,-14.577778)
# Distant raised light courts have a dark architectural plinth, preventing a flat
# white panel at walking level. Opaque backing is behind the open circulation.
far=bpy.data.collections['CITY | D Distant city']
dark=bpy.data.materials['CITY2 | Remote concrete']
for label,lo,hi in [('West court base',(-160,170,-.7),(-32,172,12)),('East court base',(-32,189,-.7),(50,191,14))]:
    o=box('CITY2 | '+label,[(a+b)/2 for a,b in zip(lo,hi)],[b-a for a,b in zip(lo,hi)],dark,far)
    o['city_solid']=True;o['composition_role']='deep lit space grounded by opaque plinth'
    uv=o.data.uv_layers.new(name='UVMap')
    for p in o.data.polygons:
        axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
        for li in p.loop_indices:
            co=o.data.vertices[o.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[axes[0]]/4,co[axes[1]]/4)
bpy.data.materials['CITY2 | Light court rear wall'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=18
# Preserve physical gait speed after the earlier width adjustment.
for letter in 'ABCD':
    p=bpy.data.objects['FH Angel '+letter+' | Path'];start=p['route_start'];direction=p['route_direction']
    for fc in curves(p.animation_data.action):
        if fc.data_path=='location' and fc.array_index<2:
            for k in fc.keyframe_points:k.co.y=start[fc.array_index]+direction[fc.array_index]*p['speed_m_s']*(k.co.x-1)/30
            fc.update()
s.frame_set(1);s['composition_opening_finish']=True
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('OPENINGS_FINISHED',flush=True)
