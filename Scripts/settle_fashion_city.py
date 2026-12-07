"""Final circulation/support corrections after the megastructure scale change."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box,curves
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
details=bpy.data.collections['CITY | Улица и аналоговая техника']
for o in list(details.objects):
    if 'Road kerb' in o.name or 'Low approach step' in o.name:bpy.data.objects.remove(o,do_unlink=True)
box('CITY | Platform approach step',(-20,27.35,.05),(6,.7,.1),bpy.data.materials['CITY | Aged concrete edges'],details)
for o in details.objects:
    if o.name.startswith(('CITY | Speaker pole 1','CITY | Old loudspeaker 1','CITY | Speaker grille 1')):
        o.location.x-=13.6;o.location.y+=44
    if o.name.startswith(('CITY | Empty public bench seat 1','CITY | Bench support 1')):
        o.location.x-=12.9;o.location.y+=51
housing=bpy.data.objects['CITY | Public display housing'];housing.location.y=31.69;housing.dimensions.y=.9
bpy.data.objects['CITY | Recessed screen glass'].location.y=31.23
bpy.data.objects['CITY | Public message'].location.y=31.17
for name in ['CITY | Public display housing','CITY | Recessed screen glass','CITY | Public message']:bpy.data.objects[name].location.x+=1
o=bpy.data.objects.get('CITY | White incision 2 0')
if o:bpy.data.objects.remove(o,do_unlink=True)
floor=bpy.data.objects['FH | Continuous floor'];floor.location.y=166;floor.dimensions.y=360
bpy.data.objects['CITY | District retaining wall North'].location.y=344
for label in ['West','East']:
    o=bpy.data.objects['CITY | District retaining wall '+label];o.location.y=166;o.dimensions.y=360
for letter,start,direction in [('E',(-2,80),(0,1)),('F',(-10,96),(1,0)),('G',(-27,173),(1,.1))]:
    root=bpy.data.objects['FH Angel '+letter+' | Path'];length=math.hypot(*direction);dx,dy=[v/length for v in direction]
    root.rotation_euler.z=math.atan2(dx,-dy)
    for fc in curves(root.animation_data.action):
        if fc.data_path=='location' and fc.array_index<2:
            for k in fc.keyframe_points:k.co.y=start[fc.array_index]+(dx,dy)[fc.array_index]*root['speed_m_s']*(k.co.x-1)/30
            fc.update()
    root['route_start']=list(start);root['route_direction']=[dx,dy]
fog=bpy.data.materials['FH | Depth haze'];mapper=next(n for n in fog.node_tree.nodes if n.type=='MAP_RANGE')
mapper.inputs['From Min'].default_value=.036;mapper.inputs['To Min'].default_value=.008
bpy.data.objects['CITY | Near wall reflected light'].data.energy=900
for o in details.objects:
    if o.name.startswith('CITY | Bench support'):
        o.location.z=.21;o.dimensions.z=.42
s.frame_set(1)
t=bpy.data.texts.new('Fashion | City circulation finish.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('CITY_CIRCULATION_AND_SUPPORTS_SAVED',flush=True)
