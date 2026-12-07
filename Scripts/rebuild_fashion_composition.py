"""Reference-led architectural rebuild. Manual background authoring; no autoexec."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy, math, sys, json, shutil
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Artifacts/FashionRebuild'; OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box, material, area, collection, original_snapshot, curves
import organize_blender_hierarchy as hierarchy

MASTER=PERSONA_MASTER
s=bpy.data.scenes['Fashion | City']; bpy.context.window.scene=s; s.frame_set(1)
root=bpy.data.collections['LOCATION | Fashion City']
assert not bpy.data.collections.get('CITY | 01 Composition'), 'Rebuild exists; use a local correction.'
backup=OUT/'persona_01_before_rebuild.blend'
if not backup.exists(): shutil.copy2(MASTER,backup)
unrelated=[o.name for o in bpy.data.objects if o not in set(root.all_objects)]
(OUT/'unrelated_before.json').write_text(json.dumps(original_snapshot(unrelated),ensure_ascii=False),encoding='utf-8')

# Keep the rejected set editable in the common archive, out of the active shot.
archive=collection('ARCHIVE | Fashion City before composition rebuild',bpy.data.collections['99 | Архив'])
for name in ['FH | Архитектура','FH | Свет и атмосфера']:
    c=bpy.data.collections[name]
    archive.children.link(c)
    for parent in list(bpy.data.collections):
        if parent!=archive and c.name in parent.children: parent.children.unlink(c)
archive['reason']='Rejected plaza composition; retained as editable history, 2026-11-15.'

arch=collection('CITY | 01 Composition',root)
near=collection('CITY | A Close right monolith',arch)
middle=collection('CITY | B Monumental crossing',arch)
rear=collection('CITY | C Deep structural courts',arch)
far=collection('CITY | D Distant city',arch)
ground=collection('CITY | E Continuous ground and perimeter',arch)
lights=collection('CITY | 02 Light and depth',root)

dark=material('CITY2 | Foreground charcoal',(.047,.055,.066),.94)
concrete=material('CITY2 | Matte cold concrete',(.135,.15,.175),.93)
secondary=material('CITY2 | Deep concrete',(.112,.129,.155),.96)
distant=material('CITY2 | Remote concrete',(.19,.215,.25),.96)
floor_mat=material('CITY2 | Quiet ground',(.065,.075,.09),.72)
white=material('CITY2 | Light court rear wall',(.65,.74,.85),1)
bs=white.node_tree.nodes['Principled BSDF']
bs.inputs['Emission Color'].default_value=(.8,.89,1,1)
bs.inputs['Emission Strength'].default_value=6

def mass(name,lo,hi,mat,col,role='structural'):
    ob=box('CITY2 | '+name,tuple((a+b)/2 for a,b in zip(lo,hi)),tuple(b-a for a,b in zip(lo,hi)),mat,col)
    ob['composition_role']=role; ob['city_solid']=True
    # Box-projection UVs, editable physical-size mesh, no transform scale or bevel noise.
    uv=ob.data.uv_layers.new(name='UVMap')
    for p in ob.data.polygons:
        axis=max(range(3),key=lambda i:abs(p.normal[i])); axes=[i for i in range(3) if i!=axis]
        for li in p.loop_indices:
            co=ob.data.vertices[ob.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[axes[0]]/4,co[axes[1]]/4)
    return ob

# A close building corner occupies the reference's right 44 percent. Its mass
# continues behind/right of the camera instead of revealing a freestanding slab.
wall=mass('Right foreground building',(0,0,-.7),(90,62,180),dark,near,'close right occluder')
angle=math.radians(-18); rot=Matrix.Rotation(angle,4,'Z')
corner=Vector((.36,5,0)); wall.location=corner+rot@Vector((45,31,89.65)); wall.rotation_euler.z=angle
wall.pass_index=2

# One connected primary megaframe: thick piers, deep spanning volumes, asymmetric levels.
mass('Central load-bearing pier',(-10.8,34,-1),(-3.0,57,190),concrete,middle,'dominant central vertical')
mass('Left load-bearing pier',(-33,47,-1),(-24,70,164),secondary,middle)
mass('Right load-bearing pier',(13,41,-1),(24,70,170),concrete,middle)
mass('Upper left crossing',(-27,51,24),(-8.2,65,28.2),concrete,middle,'upper left opening lintel')
mass('Upper right crossing',(-5,44,14.8),(17,56,18.0),concrete,middle,'right opening lintel')
mass('Left lower inhabited volume',(-39,57,8.1),(-8.7,71,11.8),secondary,middle,'lower left opening lintel')
# This return supports the far end of the lower inhabited volume.
mass('Left return wall',(-47,52,-1),(-37,89,142),secondary,middle)

# Rear structural courts are intentionally offset in x, y and height, never a row of towers.
mass('Court one west pier',(-35,85,-1),(-28,106,148),secondary,rear)
mass('Court one middle pier',(-17.8,82,-1),(-11.5,105,173),concrete,rear)
mass('Court one east pier',(-1.1,80,-1),(5.0,108,162),secondary,rear)
mass('Court one high spanning volume',(-31,92,32), (2.5,107,37),secondary,rear)
mass('Court one lower spanning volume',(-30,93,15.2),(-14,108,19.5),secondary,rear)
mass('Court one east lintel',(-14,95,20.4),(20,110,24.8),concrete,rear)
mass('Court one east return',(17,87,-1),(28,119,180),secondary,rear)
# Oversized slots are genuine voids with floor and deep returns, not emissive strips.
mass('Court two west support',(-53,119,-1),(-43,147,185),distant,far)
mass('Court two inner support',(-26,123,-1),(-20,151,200),distant,far)
mass('Court two middle support',(-8.6,120,-1),(-3.7,149,176),distant,far)
mass('Court two east support',(9.2,124,-1),(17.5,153,188),distant,far)
mass('Court two west transfer',(-46,133,29),(-23,146,34),distant,far)
mass('Court two east transfer',(-23,137,42),(13,151,48),distant,far)
mass('Court two lower bridge',(-6,137,10.8),(13,150,14.1),distant,far)
# Rear light chambers: broad lit interior back walls, many metres behind the openings.
mass('West light court back',(-53,172,-.6),(-18,174,210),white,far,'illuminated distant space')
mass('East light court back',(-18,191,-.6),(28,193,220),white,far,'illuminated distant space')
mass('Rear middle buttress',(-22,156,-1),(-13,180,205),distant,far)
mass('Remote west return',(-67,141,-1),(-54,175,198),distant,far)

# All openings have a continuous, flat floor and physically closed outer boundaries.
mass('Continuous court floor',(-100,-45,-1.5),(110,206,0),floor_mat,ground,'walkable continuous ground')
mass('West district boundary',(-100,-45,-2),(-96,202,220),secondary,ground)
mass('East district boundary',(106,-45,-2),(110,202,220),secondary,ground)
mass('South district boundary',(-96,-45,-2),(106,-41,160),secondary,ground)
mass('North district boundary',(-100,202,-2),(110,206,230),secondary,ground)

# Reuse the already independent Angels and their gait/sole corrections. Only their
# path channels change to fit the new walkable ground; the authored rigs are intact.
routes=[('A',(-7.6,23),(1,0)),('B',(-1.0,43),(0,1)),('C',(-20.7,68),(-.05,1)),('D',(-1.9,114),(0,1))]
for letter,start,direction in routes:
    p=bpy.data.objects['FH Angel '+letter+' | Path']
    length=math.hypot(*direction); dx,dy=[v/length for v in direction]
    p.rotation_euler.z=math.atan2(dx,-dy)
    for fc in curves(p.animation_data.action):
        if fc.data_path=='location' and fc.array_index<2:
            for k in fc.keyframe_points:
                k.co.y=start[fc.array_index]+(dx,dy)[fc.array_index]*p['speed_m_s']*(k.co.x-1)/30
            fc.update()
    p['route_start']=list(start);p['route_direction']=[dx,dy]
for letter in 'EFG':
    c=bpy.data.collections['FH Angel '+letter];c.hide_render=True
    def hide_layer(layer):
        if layer.collection==c:layer.exclude=True
        for child in layer.children:hide_layer(child)
    for vl in s.view_layers:hide_layer(vl.layer_collection)

base=bpy.data.objects['FH | Camera composition']
base.location=(0,0,1.65)
base.rotation_euler=Vector((0,1,math.tan(math.radians(8.4)))).to_track_quat('-Z','Y').to_euler()
base['handheld_strength']=0.0
s.camera.data.lens=32;s.camera.data.shift_x=0;s.camera.data.shift_y=0;s.camera.data.clip_end=700
s.camera.data.dof.use_dof=False

world=bpy.data.worlds.new('CITY2 | Cold overcast air');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.48,.55,.66,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.42
s.world=world;world.mist_settings.start=12;world.mist_settings.depth=165
area('CITY2 | Court sky',(-10,65,95),(-10,65,0),145000,110,100,lights)
area('CITY2 | Broad reflected sky',(-18,-10,30),(-8,40,12),16000,42,45,lights)
area('CITY2 | West court radiance',(-35,163,45),(-20,40,10),90000,30,75,lights)
area('CITY2 | East court radiance',(1,181,48),(-1,37,9),110000,30,80,lights)

fog=bpy.data.materials.new('CITY2 | Distance atmosphere');fog.use_nodes=True
ns=fog.node_tree.nodes;ls=fog.node_tree.links;ns.clear()
v=ns.new('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(.64,.71,.82,1)
v.inputs['Anisotropy'].default_value=.18
tex=ns.new('ShaderNodeTexCoord');sep=ns.new('ShaderNodeSeparateXYZ');ls.new(tex.outputs['Generated'],sep.inputs[0])
den=ns.new('ShaderNodeMapRange');den.inputs['From Min'].default_value=0;den.inputs['From Max'].default_value=1
den.inputs['To Min'].default_value=.005;den.inputs['To Max'].default_value=.014
ls.new(sep.outputs['Y'],den.inputs['Value']);ls.new(den.outputs[0],v.inputs['Density'])
v.inputs['Emission Color'].default_value=(.48,.57,.72,1);v.inputs['Emission Strength'].default_value=.0014
out=ns.new('ShaderNodeOutputMaterial');ls.new(v.outputs['Volume'],out.inputs['Volume'])
vol=box('CITY2 | Atmospheric volume',(0,100,110),(250,300,240),fog,lights)
vol.display_type='WIRE';vol['surface_audit']='Volume boundary; no surface shader'

s.render.engine='BLENDER_EEVEE';s.eevee.use_raytracing=True
s.eevee.taa_render_samples=64;s.eevee.volumetric_samples=64;s.eevee.volumetric_tile_size='4'
s.eevee.use_volume_custom_range=True;s.eevee.volumetric_start=.1;s.eevee.volumetric_end=240
s.eevee.shadow_pool_size='1024'
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.image_settings.media_type='IMAGE'
s.render.filepath='//../Artifacts/FashionRebuild/persona_city_final.png'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
# The existing independently authored PERSONA compositor remains available.
s.render.use_compositing=True
s['purpose']='Reference-led monumental city for PERSONA clothing film; architecture-first composition.'
s['composition_reference']='FH | Clothing reference (second user image); right wall, central pier, offset bridges, layered courts.'
s['art_direction']='Simple matte monoliths; actual deep luminous courts; no plaza, screens, poles, wires, facade light strips.'
s['composition_rebuilt']='2026-11-15'
s.frame_set(1)
note=bpy.data.texts.new('Fashion | Composition rebuild guide')
note.write('FASHION CITY — REFERENCE COMPOSITION\nWorking scene: Fashion | City. F12 renders the shot.\nEye height 1.65 m, 32 mm, fixed composition; reusable handheld system retained at strength 0.\nA: close charcoal building corner; B: primary piers and crossings; C/D: staggered structural courts and distant lit spaces.\nAll openings are real voids. Ground is continuous. Four independent Angels retain their animated rigs.\nRejected architecture and lighting: 99 | Архив / ARCHIVE | Fashion City before composition rebuild.\nNo game/Unreal integration. All new materials are location-owned. Reference pixels remain packed.\n')
source=bpy.data.texts.new('Fashion | Rebuild composition.py');source.write(Path(__file__).read_text(encoding='utf-8'));source.use_module=False
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
print('REFERENCE_COMPOSITION_SAVED',flush=True)
