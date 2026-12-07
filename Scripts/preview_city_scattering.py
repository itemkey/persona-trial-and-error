"""Read-only diagnostic of area-light scattering, never rebuilds CITY3."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
axis=Vector((-.4181044,.9083989,0))
for c in bpy.data.collections['CITY3 | Urban blockout'].children:
    values=[(o.matrix_world@Vector(corner)).dot(axis) for o in c.all_objects if o.type=='MESH' for corner in o.bound_box]
    if values: print('ACTUAL_DEPTH',c.name,round(min(values),2),round(max(values),2),flush=True)
s.eevee.use_volumetric_shadows=False
s.render.dither_intensity=0
for o in bpy.data.collections['CITY3 | Atmosphere and lighting'].objects:
    if o.type=='LIGHT' and o.data.type=='AREA':
        o.data.volume_factor=.7
        o.data.use_shadow=False
        print('SHADOW',o.name,o.data.use_shadow_jitter)
g=s.compositing_node_group
rl=next(n for n in g.nodes if n.type=='R_LAYERS')
mono=next(n for n in g.nodes if n.type=='HUE_SAT')
bpy.data.materials['CITY3 | Distance extinction'].node_tree.nodes['Cold scattering without self illumination'].inputs['Anisotropy'].default_value=.1
s.render.resolution_x=1120;s.render.resolution_y=630
s.render.filepath=str(ROOT/'Artifacts/FashionAtmosphere/scattering_test.png')
bpy.ops.render.render(write_still=True,scene=s.name)
