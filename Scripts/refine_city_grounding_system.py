
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,math,time,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Grounding';s=bpy.context.scene;s.frame_set(518)
col=bpy.data.collections['CITY3 | Atmosphere and lighting']
# Preserve the art-directed atmospheric transport as a fast Eevee approximation,
# while the paired surface light is always occluded by real geometry.
for o in list(col.all_objects):
    if o.type!='LIGHT' or not o.name.startswith('CITY3 | Street shaft from'):continue
    fog=o.copy();fog.data=o.data.copy();fog.name=o.name.replace('Street shaft from','Air scattering from');fog.data.name=fog.name;col.objects.link(fog)
    fog.data.diffuse_factor=0;fog.data.specular_factor=0;fog.data.transmission_factor=0;fog.data.use_shadow=False
    fog['purpose']='Volume-only Eevee approximation for the established haze; does not illuminate surfaces or erase their shadows.'
    o.data.volume_factor=0
    o['purpose']='Surface counterpart with real shadow maps for any added object.'
sky=bpy.data.objects['CITY3 | Diffuse sky return'];sky.data.angle=math.radians(35);sky.data.energy=.7
fill=bpy.data.objects['CITY3 | Forecourt soft return'];fill.data.energy=950;fill.data.size=1.6;fill.data.size_y=2.4
# A ground probe supplements screen-space reflection when the reflecting object leaves the frame.
# It is a surface facility, not tied to the filmed person.
probe=bpy.data.objects['CITY3 | Ground reflections — automatic'];probe.location=(0,15,.025);probe.scale=(45,70,1)
s.render.filepath=str(OUT/'system_pass2.png');bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
t=time.perf_counter();bpy.ops.render.render(write_still=True);print('PASS2_SECONDS',time.perf_counter()-t,flush=True)
