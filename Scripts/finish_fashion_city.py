"""Monumental infrastructure pass and mesh-based foot grounding; no stock asset edits."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy
import json
import sys
import math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionCity'
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box, area, curves
from revise_fashion_city import cable
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
assert not s.get('infrastructure_finish'), 'Use a local follow-up instead of repeating this pass.'
buildings=bpy.data.collections['CITY | Здания'];details=bpy.data.collections['CITY | Улица и аналоговая техника'];lights=bpy.data.collections['FH | Свет и атмосфера']
concrete=bpy.data.materials['FH | Charcoal concrete'];dark=bpy.data.materials['CITY | Black recesses'];metal=bpy.data.materials['CITY | Painted analogue hardware'];white=bpy.data.materials['CITY | Overexposed white light']
# The city is a set of immense solid buildings, with no legible roof in the final shot.
# Remove the small office facade rhythm as a single grouped operation.
for o in list(buildings.objects):
    if ' floor ' in o.name or ' window ' in o.name:
        bpy.data.objects.remove(o,do_unlink=True)
specs={
 'Civic block':((-45,72),(60,80),300),
 'Ministry':((-57,138),(54,64),380),
 'Exchange':((-7,142),(24,50),265),
 'Housing slab':((-79,219),(64,60),340),
 'Signal tower':((19,235),(36,40),430),
 'Remote offices':((-30,274),(42,54),470),
 'East block':((60,132),(55,66),320),
 'East tower':((74,247),(46,54),490),
 'Outer west':((-106,86),(38,72),310),
}
for label,((x,y),(w,d),h) in specs.items():
    obj=bpy.data.objects['CITY | '+label];obj.location=(x,y,h/2-.1);obj.dimensions=(w,d,h)
    crown=bpy.data.objects['CITY | '+label+' crown'];crown.location=(x-.5,y+1,h+1.6);crown.dimensions=(w*.85,d*.8,3.4)
    plant=bpy.data.objects['CITY | '+label+' rooftop plant'];plant.location=(x+w*.17,y,h+5);plant.dimensions=(w*.25,d*.3,3.4)
    base=bpy.data.objects['CITY | '+label+' base'];base.location=(x,y-d/2-.10,2.5);base.dimensions=(w,.26,5)
    # Sparse monumental cuts establish industrial scale without conventional windows.
    for j in [-1,1]:
        xx=x+j*w*.29;front=y-d/2
        support=box(f'CITY | {label} service spine {j}',(xx,front-.35,h*.43),(3.8,.9,h*.82),dark,buildings)
        for k,(z,hh) in enumerate([(12,16),(42,22),(88,35)]):
            box(f'CITY | {label} light scar {j} {k}',(xx+.45,front-.84,z),(.65,.06,hh),white,buildings)
    if label in ['Ministry','Exchange']:
        area('CITY | '+label+' white haze',(x,y-d/2-1,35),(x,15,3),4800,2,36,lights)
# Shift the near facade's existing large equipment coherently with its right edge.
for o in list(buildings.objects):
    if o.name.startswith(('CITY | White vertical recess','CITY | White incision')):
        o.location.x-=7
        if 'recess' in o.name:
            o.location.y=31.775;o.dimensions.y=.57
for o in details.objects:
    if o.name in ['CITY | Public display housing','CITY | Recessed screen glass','CITY | Public message']:
        o.location.x-=7
        # Housing is firmly embedded; glass and text retain clean depth separation.
        o.location.y+=.45
for i in range(3):bpy.data.objects[f'CITY | Incision spill {i}'].location.x-=7
wall=bpy.data.objects['FH | Foreground wall'];wall.location=(43.225,44,179.9);wall.dimensions=(73.55,90,360)
wall['city_solid']=True
# Supported massive utility crossings high above the plaza; open air remains between blocks.
box('CITY | Utility transfer bridge',(-4.2,71,29),(22.7,18,9),concrete,buildings,.055)
box('CITY | Bridge dark soffit',(-4.2,71,24.43),(22.7,18,.10),dark,buildings)
for i in range(2):
    pts=[(-15.3,64+i*4,35),(6.8,64+i*4,35)]
    cable(f'CITY | Large pressure conduit {i}',pts,.72,metal,details)
# Ground fixtures sit outside circulation and are attached to their supporting structure.
platform=bpy.data.objects['CITY | Civic pedestrian platform'];platform.location.x=-43;platform.dimensions.x=64
for o in details.objects:
    if 'Low approach step' in o.name:o.location.x=-20
    if 'Camera mount 0' in o.name:o.location=(-15.05,31.75,5.2);o.dimensions=(.3,.6,.12)
    if 'Surveillance camera 0' in o.name:o.location=(-15.2,31.4,5.12)
    if 'Black camera face 0' in o.name:o.location=(-15.2,31.11,5.05)
    if 'Camera mount 1' in o.name:o.location=(6.22,7,5.5);o.dimensions=(.6,.18,.12)
for o in list(details.objects):
    if 'Sagging service cable' in o.name:
        for sp in o.data.splines:
            for p in sp.points:
                # Left anchors now meet the shifted building side at x=-15.
                t=(p.co.x+8)/14.5;p.co.x-=7*(1-t)
# Dark wet plaza and luminous haze rising until the top of every tower disappears.
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.22,.26,.32,1)
s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
bpy.data.objects['CITY | Cloud cover'].data.energy=220000
bpy.data.objects['CITY | Near wall reflected light'].data.energy=1800
volume=bpy.data.objects['FH | Atmospheric volume'];volume.location=(0,160,250);volume.dimensions=(280,350,500)
fog=bpy.data.materials['FH | Depth haze']
mapper=next(n for n in fog.node_tree.nodes if n.type=='MAP_RANGE')
mapper.inputs['From Min'].default_value=.015;mapper.inputs['From Max'].default_value=.20
mapper.inputs['To Min'].default_value=.014;mapper.inputs['To Max'].default_value=.055
s.eevee.volumetric_end=380;s.eevee.volumetric_samples=64
bpy.data.objects['FH | Camera composition'].rotation_euler=Vector((-.309,.951,.18)).to_track_quat('-Z','Y').to_euler()
s.camera.data.clip_end=800
s.view_settings.exposure=-.15
# Correct the small float introduced when recorded ankle heights meet PERSONA's rounded feet.
# A periodic root-height channel follows the actual evaluated soles; no handler or autoexec.
ground_report=[]
for i in range(7):
    prefix='FH Angel '+chr(65+i);body=bpy.data.objects[prefix+' | Body'];root=bpy.data.objects[prefix+' | Path'];period=int(root['cycle_frames'])
    zs=[];mins=[]
    for frame in range(1,period+1):
        s.frame_set(frame)
        ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
        bottom=min((ev.matrix_world@v.co).z for v in mesh.vertices);ev.to_mesh_clear()
        zs.append(root.location.z+.006-bottom);mins.append(bottom)
    fc=next(f for f in curves(root.animation_data.action) if f.data_path=='location' and f.array_index==2)
    fc.keyframe_points.clear()
    for frame,z in enumerate(zs+[zs[0]],1):
        key=fc.keyframe_points.insert(frame,z,options={'FAST'});key.interpolation='LINEAR'
    fc.update();fc.modifiers.new('CYCLES')
    root['grounding']='Periodic root height baked from evaluated sole vertices; 6 mm clearance'
    ground_report.append({'actor':prefix,'before_min':min(mins),'before_max':max(mins),'frames':period})
(OUT/'grounding.json').write_text(json.dumps(ground_report,indent=2),encoding='utf-8')
s['infrastructure_finish']=True;s['art_direction']='Infrastructure horror: 265–490 m megastructures disappearing in height fog; no ordinary street scale'
s.frame_set(1)
note=bpy.data.texts['Fashion | City — инструкция']
note.write('\nУТОЧНЕНИЕ СТИЛЯ: инфраструктурный ужас. Здания 265–490 м, верхние части теряются в высотном тумане; крупные глухие массы и коммуникации вместо обычных городских фасадов.\nВысота персонажей автоматически скорректирована запечённой периодической дорожкой Path.location.z по нижней точке подошв.\n')
t=bpy.data.texts.new('Fashion | Infrastructure finish.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('INFRASTRUCTURE_AND_GROUNDING_SAVED',flush=True)
