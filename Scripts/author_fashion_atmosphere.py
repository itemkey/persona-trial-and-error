"""Light the USER-EDITED CITY3. No architecture rebuilding or transform changes."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,math,json,shutil
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphere';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box,material,collection,original_snapshot
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
import organize_blender_hierarchy as hierarchy
MASTER=PERSONA_MASTER
assert not bpy.data.collections.get('CITY3 | Atmosphere and lighting'),'Atmosphere exists; use targeted adjustments.'
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | Fashion City'];arch=bpy.data.collections['CITY3 | Urban blockout']
source_cam=bpy.data.objects['HUB.01 | Room'];city=list(arch.all_objects)
if not (OUT/'persona_01_user_city_before_atmosphere.blend').exists():shutil.copy2(MASTER,OUT/'persona_01_user_city_before_atmosphere.blend')
outside=[o.name for o in bpy.data.objects if o not in set(root.all_objects)]
baseline={'city_geometry':geometry_snapshot(city),'hub_camera':camera_snapshot(source_cam),'unrelated_objects':original_snapshot(outside)}
(OUT/'baseline.json').write_text(json.dumps(baseline,ensure_ascii=False),encoding='utf-8')

setup=collection('CITY3 | Atmosphere and lighting',root)
camera=source_cam.copy();camera.data=source_cam.data.copy();camera.parent=None
camera.name='CITY3 | Main camera — HUB Room view';camera.data.name='CITY3 | Approved 20 mm lens'
setup.objects.link(camera) # Object.copy preserves exact transform components without matrix decomposition.
camera.animation_data_clear();s.camera=camera
camera['source_camera']='HUB.01 | Room';camera['composition']='Exact author camera transform and projection; 16:9 delivery'
assert camera_snapshot(camera)==camera_snapshot(source_cam)

# Location-owned matte materials. Geometry, UVs and material-slot indices remain intact.
concrete=material('CITY3 | Matte charcoal architecture',(.105,.116,.135),.93)
near=material('CITY3 | Close wall charcoal',(.055,.064,.077),.94)
ground=material('CITY3 | Dark quiet ground',(.025,.030,.038),.4)
ground.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.16
white=material('CITY3 | Cold white city source',(.72,.78,.86),.7)
bs=white.node_tree.nodes['Principled BSDF'];bs.inputs['Emission Color'].default_value=(.83,.91,1,1);bs.inputs['Emission Strength'].default_value=36
white['source_material']='lighter'
own=set(root.all_objects);emitters=list(bpy.data.collections['CITY3 | City Lighters'].all_objects)
source_faces={}
for o in emitters:
    faces=[]
    nm=o.matrix_world.to_3x3().inverted().transposed()
    for p in o.data.polygons:
        mat=o.data.materials[p.material_index] if p.material_index<len(o.data.materials) else None
        if not mat or mat.name!='lighter':continue
        vs=[o.matrix_world@o.data.vertices[i].co for i in p.vertices]
        n=(nm@p.normal).normalized()
        area=sum((vs[i]-vs[0]).cross(vs[i+1]-vs[0]).length*.5 for i in range(1,len(vs)-1))
        faces.append((vs,n,area))
    source_faces[o.name]=faces
for o in city:
    if o.type!='MESH':continue
    if any(other not in own and other.data==o.data for other in bpy.data.objects):o.data=o.data.copy()
    isground=o.get('urban_role')=='ground' or o.name=='CITY3 | GROUND Continuous city ground'
    isnear=o in set(bpy.data.collections['CITY3 | F0 Foreground building'].all_objects)
    mat=ground if isground else near if isnear else concrete
    if o in emitters:
        for i,old in enumerate(o.data.materials):o.data.materials[i]=white if old and old.name=='lighter' else concrete
    elif len(o.data.materials):
        for i in range(len(o.data.materials)):o.data.materials[i]=mat
    else:o.data.materials.append(mat)

# One area per authored source, fitted to its CITY-FACING emissive faces rather
# than to its much larger solid-object bounding box. No per-polygon lights.
light_report=[]
city_target=source_cam.matrix_world.translation+Vector((-.418,.908,0))*145+Vector((0,0,25))
for source in emitters:
    faces=source_faces[source.name]
    assert faces,source.name+' has no lighter faces'
    center=sum(((sum(vs,Vector())/len(vs))*area for vs,n,area in faces),Vector())/sum(area for vs,n,area in faces)
    toward=(city_target-center).normalized()
    candidates=[f for f in faces if abs(f[1].z)<.5 and f[1].dot(toward)>.15]
    seed=max(candidates,key=lambda f:f[2]*max(.01,f[1].dot(toward)))
    selected=[f for f in candidates if f[1].dot(seed[1])>.94]
    n=sum((normal*a for vs,normal,a in selected),Vector()).normalized()
    z=-n;x=Vector((0,0,1)).cross(z).normalized();y=z.cross(x).normalized()
    points=[v for vs,normal,a in selected for v in vs]
    xmin,xmax=min(v.dot(x) for v in points),max(v.dot(x) for v in points)
    ymin,ymax=min(v.dot(y) for v in points),max(v.dot(y) for v in points)
    depth=sum((sum(vs,Vector())/len(vs)).dot(n)*a for vs,normal,a in selected)/sum(a for vs,normal,a in selected)
    center=x*((xmin+xmax)/2)+y*((ymin+ymax)/2)+n*(depth+.35)
    data=bpy.data.lights.new('CITY3 | Radiance from '+source.name,'AREA')
    data.shape='RECTANGLE';data.size=xmax-xmin;data.size_y=ymax-ymin
    data.color=(.83,.91,1);data.energy=data.size*data.size_y*650
    data.use_shadow=True;data.use_shadow_jitter=True;data.volume_factor=.7
    data.specular_factor=.025 if source.name=='Cube.019' else .4
    ob=bpy.data.objects.new(data.name,data);setup.objects.link(ob);ob.location=center
    ob.rotation_euler=Matrix((x,y,z)).transposed().to_euler()
    ob['source_mesh']=source.name;ob['purpose']='Eevee radiance matching the authored lighter material region'
    light_report.append({'object':ob.name,'source':source.name,'selected_faces':len(selected),'position':list(center),'normal':list(n),'size':[data.size,data.size_y],'power_w':data.energy})
(OUT/'source_lights.json').write_text(json.dumps(light_report,indent=2),encoding='utf-8')

# In Eevee this surface-only return represents diffuse indirect skylight.
# Fog and source highlights continue to receive light from the four authored regions.
data=bpy.data.lights.new('CITY3 | Diffuse sky return','SUN');data.energy=1.8
data.color=(.83,.91,1);data.angle=.6;data.use_shadow=False;data.specular_factor=0;data.volume_factor=0
ob=bpy.data.objects.new(data.name,data);setup.objects.link(ob)
ob.rotation_euler=Vector((-.418,.908,-.3)).to_track_quat('-Z','Y').to_euler()
ob['purpose']='Diffuse ambient return for stylized surfaces only; no volume contribution or floor highlight'

# Disable the inspection rig as a collection; keep it editable and selectable.
inspection=bpy.data.collections['CITY3 | Clay inspection light'];inspection.hide_render=True
def exclude(layer):
    if layer.collection==inspection:layer.exclude=True
    for c in layer.children:exclude(c)
for vl in s.view_layers:exclude(vl.layer_collection)
s.world.use_fake_user=True
world=bpy.data.worlds.new('CITY3 | Cold night atmosphere');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.20,.23,.29,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.12;s.world=world

# One smooth WORLD-ANCHORED volume. No noise texture, no uniform emission,
# no camera-following density, and no abrupt shell boundaries in the shot.
fog=bpy.data.materials.new('CITY3 | Distance extinction');fog.use_nodes=True
ns=fog.node_tree.nodes;ls=fog.node_tree.links;ns.clear()
tex=ns.new('ShaderNodeTexCoord');tex.name='World-anchored box coordinates'
scale=ns.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(850,720,840);ls.new(tex.outputs['Generated'],scale.inputs[0])
pos=ns.new('ShaderNodeVectorMath');pos.operation='ADD';pos.inputs[1].default_value=(-450,-100,-80);ls.new(scale.outputs['Vector'],pos.inputs[0])
dot=ns.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(-.4181044,.9083989,0);ls.new(pos.outputs['Vector'],dot.inputs[0])
density=ns.new('ShaderNodeMapRange');density.name='Depth density — clear foreground to lost skyline';density.interpolation_type='SMOOTHERSTEP'
density.inputs['From Min'].default_value=20;density.inputs['From Max'].default_value=300
density.inputs['To Min'].default_value=.003;density.inputs['To Max'].default_value=.018;ls.new(dot.outputs['Value'],density.inputs['Value'])
vol=ns.new('ShaderNodeVolumePrincipled');vol.name='Cold scattering without self illumination'
vol.inputs['Color'].default_value=(.82,.86,.92,1);vol.inputs['Anisotropy'].default_value=.1
vol.inputs['Emission Strength'].default_value=0;ls.new(density.outputs['Result'],vol.inputs['Density'])
out=ns.new('ShaderNodeOutputMaterial');ls.new(vol.outputs['Volume'],out.inputs['Volume'])
ob=box('CITY3 | Bounded atmospheric medium',(-25,260,340),(850,720,840),fog,setup)
ob.display_type='WIRE';ob['surface_audit']='Volume-only boundary; no surface shader'

# Minimal compositor: restrained chroma and highlight-only glow.
if s.compositing_node_group:s.compositing_node_group.use_fake_user=True
g=bpy.data.node_groups.new('CITY3 | Cinematic atmosphere','CompositorNodeTree')
g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor');s.compositing_node_group=g
rl=g.nodes.new('CompositorNodeRLayers');rl.scene=s;rl.layer=s.view_layers[0].name
mono=g.nodes.new('CompositorNodeHueSat');mono.inputs['Saturation'].default_value=.5;g.links.new(rl.outputs['Image'],mono.inputs['Image'])
glow=g.nodes.new('CompositorNodeGlare');glow.inputs['Type'].default_value='Fog Glow';glow.inputs['Quality'].default_value='Medium';glow.inputs['Strength'].default_value=.12
if 'Threshold' in glow.inputs:glow.inputs['Threshold'].default_value=2.5
g.links.new(mono.outputs['Image'],glow.inputs['Image'])
go=g.nodes.new('NodeGroupOutput');g.links.new(glow.outputs['Image'],go.inputs['Image'])

s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=128;s.eevee.volumetric_samples=64;s.eevee.volumetric_tile_size='4'
s.eevee.use_volume_custom_range=True;s.eevee.volumetric_start=.1;s.eevee.volumetric_end=600
s.eevee.volumetric_sample_distribution=.75;s.eevee.use_volumetric_shadows=False;s.eevee.volumetric_shadow_samples=16
s.eevee.shadow_ray_count=3;s.eevee.shadow_step_count=8;s.eevee.use_raytracing=False
s.render.use_compositing=True;s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.pixel_aspect_x=1;s.render.pixel_aspect_y=1
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//../Artifacts/FashionAtmosphere/persona_city_atmosphere.png'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
s['urban_blockout_status']='Author-approved geometry; atmospheric lighting development'
s['style_reference']='photo_2026-11-10_00-00-45.jpg — cold white light, dark foreground, distance extinction'
s['camera_reference']='Exact independent copy of HUB.01 | Room; 20 mm; 1920x1080'
s['render_budget']='RTX 3090: target <=6 seconds/frame and <=1 hour/600 frames; measure after final tuning'
s.frame_set(1);bpy.context.view_layer.update()
assert geometry_snapshot(city)==baseline['city_geometry'],'Author geometry changed'
assert camera_snapshot(source_cam)==baseline['hub_camera'],'HUB camera changed'
note=bpy.data.texts.new('Fashion | Author city atmosphere guide')
note.write('AUTHOR CITY3 — ATMOSPHERE\nWorking scene: Fashion | City. Camera: CITY3 | Main camera — HUB Room view.\nExact HUB.01 | Room transform and 20 mm projection, independent data; delivery 1920x1080.\nArchitecture is the user-edited 2026-11-16 CITY3, including my example. Never rerun earlier reconstruction scripts on this layout.\nFour radiance lights correspond to the four City Lighters meshes. Geometry and emitting face assignments preserved.\nOne world-anchored atmospheric volume, no animated noise or self illumination.\nReference: packed FH | Clothing reference. Source images and standard Blender editing remain available.\n')
t=bpy.data.texts.new('Fashion | Atmosphere authoring.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
print('AUTHOR_CITY_ATMOSPHERE_SAVED '+json.dumps(light_report),flush=True)
