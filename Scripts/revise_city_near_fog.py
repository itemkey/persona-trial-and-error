"""Dark, local radiance and ground fog; restore the existing animated Angels."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,shutil,argparse,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import curves
import organize_blender_hierarchy as hierarchy
p=argparse.ArgumentParser();p.add_argument('--save',action='store_true');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1)
arch=bpy.data.collections['CITY3 | Urban blockout'];before=geometry_snapshot(arch.all_objects);hub=camera_snapshot(bpy.data.objects['HUB.01 | Room'])
if not (OUT/'persona_01_before_near_fog.blend').exists():shutil.copy2(PERSONA_MASTER,OUT/'persona_01_before_near_fog.blend')
people=bpy.data.collections['FH | Ангелы']
people.hide_render=False;people.hide_viewport=False
for c in people.children:c.hide_render=False;c.hide_viewport=False
def enable(lc,under=False):
    under=under or lc.collection==people
    if under:lc.exclude=False;lc.hide_viewport=False
    for child in lc.children:enable(child,under)
for vl in s.view_layers:enable(vl.layer_collection)

bpy.data.lights['CITY3 | Diffuse sky return'].energy=.9
s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.06
source_report=json.loads((ROOT/'Artifacts/FashionAtmosphere/source_lights.json').read_text(encoding='utf-8'))
for item in source_report:
    data=bpy.data.objects[item['object']].data
    data.energy=item['power_w']*.65
    data.volume_factor=.12 if item['source']=='Cube.019' else 1.3
    data.use_shadow=True;data.use_shadow_jitter=True
s.eevee.use_volumetric_shadows=False
# Local shafts originate on the existing luminous regions, never in arbitrary air.
setup=bpy.data.collections['CITY3 | Atmosphere and lighting']
for source,target,power in [('Cube.018',(-10,24,0),1000000),('Cube.021',(-42,55,0),2000000)]:
    primary=bpy.data.objects['CITY3 | Radiance from '+source]
    name='CITY3 | Street shaft from '+source
    ob=bpy.data.objects.get(name)
    if ob is None:
        data=bpy.data.lights.new(name,'SPOT');ob=bpy.data.objects.new(name,data);setup.objects.link(ob)
    data=ob.data;data.energy=power;data.color=(.83,.91,1);data.spot_size=math.radians(8);data.spot_blend=.85
    data.shadow_soft_size=4;data.use_shadow=False;data.use_shadow_jitter=False
    data.diffuse_factor=0;data.specular_factor=0;data.volume_factor=1.3
    ob.location=primary.location-primary.matrix_world.to_3x3().col[1]*(primary.data.size_y*.38)
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    ob['source_mesh']=source;ob['purpose']='Volume-only approximation of diffused light from the authored luminous region; surfaces retain primary shadows'
fog=bpy.data.materials['CITY3 | Distance extinction'].node_tree;ns=fog.nodes;ls=fog.links
d=ns['Depth density — clear foreground to lost skyline']
d.inputs['To Min'].default_value=.004;d.inputs['To Max'].default_value=.018
vol=ns['Cold scattering without self illumination'];vol.inputs['Color'].default_value=(.75,.80,.88,1);vol.inputs['Anisotropy'].default_value=.25
pos=next(n for n in ns if n.type=='VECT_MATH' and n.operation=='ADD')
z=ns.get('World height') or ns.new('ShaderNodeSeparateXYZ');z.name='World height';ls.new(pos.outputs['Vector'],z.inputs['Vector'])
low=ns.get('Smooth ground fog — 0 to 14 metres') or ns.new('ShaderNodeMapRange');low.name='Smooth ground fog — 0 to 14 metres';low.interpolation_type='SMOOTHERSTEP'
low.inputs['From Min'].default_value=0;low.inputs['From Max'].default_value=14;low.inputs['To Min'].default_value=.04;low.inputs['To Max'].default_value=0
ls.new(z.outputs['Z'],low.inputs['Value'])
add=ns.get('Distance plus low air') or ns.new('ShaderNodeMath');add.name='Distance plus low air';add.operation='ADD'
ls.new(d.outputs['Result'],add.inputs[0]);ls.new(low.outputs['Result'],add.inputs[1]);ls.new(add.outputs[0],vol.inputs['Density'])
s.view_settings.exposure=-.35
bpy.data.materials['CITY3 | Cold white city source'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=110
glow=next(n for n in s.compositing_node_group.nodes if n.type=='GLARE');glow.inputs['Strength'].default_value=.18;glow.inputs['Threshold'].default_value=2
s.frame_set(1);bpy.context.view_layer.update()
# Preserve recorded bone animation and grounding; only adapt walking paths to the approved camera.
forward=Vector((-.4181044,.9083989,0));right=Vector((.9083989,.4181044,0));cam=s.camera.matrix_world.translation
routes=[(11,.23,0),(25,.45,-.1),(50,.14,.1),(75,.47,-.05),(35,.13,0),(100,.25,.05),(150,.48,-.1)]
for index,(depth,u,side) in enumerate(routes):
    path=bpy.data.objects['FH Angel '+chr(65+index)+' | Path']
    start=cam+forward*depth+right*(depth*.9*(u*2-1));heading=(forward+right*side).normalized()
    speed=float(path.get('speed_m_s',.9))
    action=path.animation_data.action
    assert not any(o!=path and o.animation_data and o.animation_data.action==action for o in bpy.data.objects)
    for fc in curves(action):
        if fc.data_path=='location' and fc.array_index in [0,1]:
            axis=fc.array_index
            for k in fc.keyframe_points:
                value=start[axis]+heading[axis]*speed*(k.co.x-1)/30
                shift=value-k.co.y;k.co.y=value;k.handle_left.y+=shift;k.handle_right.y+=shift;k.interpolation='LINEAR'
            fc.update()
    path.rotation_euler.z=math.atan2(heading.x,-heading.y)
    path['route_start']=[start.x,start.y];path['route_direction']=[heading.x,heading.y]
s.frame_set(1);bpy.context.view_layer.update()
characters=[]
for c in people.children:
    path=next(o for o in c.objects if o.type=='EMPTY' and o.name.endswith(' | Path'))
    characters.append({'name':path.name,'world':list(path.matrix_world.translation),'uvz':list(world_to_camera_view(s,s.camera,path.matrix_world.translation))})
print('ANGELS_VISIBLE_LAYER '+json.dumps(characters),flush=True)
assert before==geometry_snapshot(arch.all_objects)
assert hub==camera_snapshot(bpy.data.objects['HUB.01 | Room'])
if args.save:
    s['angels_enabled']=True;s['atmosphere_revision']='Darker city, smooth ground fog and restored recorded walking; 2026-11-16'
    s.render.filepath='//../Artifacts/FashionAtmosphereV2/persona_city_near_fog.png'
    t=bpy.data.texts.get('Fashion | Near atmosphere revision.py') or bpy.data.texts.new('Fashion | Near atmosphere revision.py')
    t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
else:
    s.render.resolution_x=1120;s.render.resolution_y=630;s.render.filepath=str(OUT/'near_fog_preview.png')
    bpy.ops.render.render(write_still=True,scene=s.name)
