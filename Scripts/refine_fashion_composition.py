"""One grouped correction from the first silhouette render. Manual background use."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
from author_fashion_hall import curves
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
assert not s.get('composition_perspective_finish')
# A wider eye-level lens matches the reference's vertical convergence. Increase
# actual mass width/height with it, keeping the screen-space mass relationships.
sx=32/18;sz=1.8
for o in bpy.data.collections['CITY | 01 Composition'].all_objects:
    if o.name=='CITY2 | Right foreground building':continue
    o.location.x*=sx;o.location.z*=sz
    for v in o.data.vertices:v.co.x*=sx;v.co.z*=sz
    o.data.update()
wall=bpy.data.objects['CITY2 | Right foreground building']
wall.location=Vector((.64,5,0))+Matrix.Rotation(math.radians(-18),4,'Z')@Vector((45,31,89.65))
bpy.data.objects['CITY2 | Court one west pier'].location.x-=14
bpy.data.objects['CITY2 | Court two west support'].location.x-=20
bpy.data.objects['CITY2 | Court one east pier'].location.x+=8
bpy.data.objects['CITY2 | Court two middle support'].location.x-=5
# Expand the distant lit room behind the newly clear left opening.
back=bpy.data.objects['CITY2 | West light court back']
lo=-160;hi=-18*sx;back.location.x=(lo+hi)/2
for v in back.data.vertices:v.co.x=(hi-lo)/2*(1 if v.co.x>0 else -1)
back.data.update()
# Widen the hidden rear transfer members so they remain supported after the pier move.
def xbounds(name,lo,hi):
    o=bpy.data.objects['CITY2 | '+name];o.location.x=(lo+hi)/2
    for v in o.data.vertices:v.co.x=(hi-lo)/2*(1 if v.co.x>0 else -1)
    o.data.update()
xbounds('Court one high spanning volume',-70,12)
xbounds('Court one lower spanning volume',-68,-14*sx)
xbounds('Court two west transfer',-103,-23*sx)
xbounds('Court two lower bridge',-18,13*sx)
# Keep the back light chamber enclosed by its opaque west return.
xbounds('Remote west return',-167,-155)
for o in bpy.data.collections['CITY | 02 Light and depth'].objects:
    o.location.x*=sx;o.location.z*=sz
    if o.type=='LIGHT':
        # Re-aim at the structural courts after the height/width correction.
        target=Vector((-12,60,15)) if 'Broad' not in o.name else Vector((-14,45,18))
        o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
        o.data.energy*=1.8
    elif o.type=='MESH':
        for v in o.data.vertices:v.co.x*=sx;v.co.z*=sz
        o.data.update()
base=bpy.data.objects['FH | Camera composition'];base.rotation_euler=Vector((0,1,math.tan(math.radians(15.9)))).to_track_quat('-Z','Y').to_euler()
s.camera.data.lens=18
for letter in 'ABCD':
    p=bpy.data.objects['FH Angel '+letter+' | Path']
    for fc in curves(p.animation_data.action):
        if fc.data_path=='location' and fc.array_index==0:
            for k in fc.keyframe_points:k.co.y*=sx
            fc.update()
    p['route_start']=[p['route_start'][0]*sx,p['route_start'][1]]
s.frame_set(1);s['composition_perspective_finish']=True
bpy.data.texts['Fashion | Composition rebuild guide'].write('\nPerspective finish: 18 mm, 15.9-degree upward view at 1.65 m. Structural widths/heights increased with the wider framing. Deep piers offset to expose broad light courts.\n')
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('COMPOSITION_PERSPECTIVE_SAVED',flush=True)
