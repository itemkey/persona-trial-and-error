"""Final local material/light polish and approved native F12 startup. No geometry edits."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPolish';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import original_snapshot
import organize_blender_hierarchy as hierarchy
MASTER=PERSONA_MASTER
bpy.context.window.scene=bpy.data.scenes['01 | HUB'];bpy.context.view_layer.update()
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | Fashion City'];city=bpy.data.collections['CITY3 | Urban blockout']
if not (OUT/'baseline.json').exists():
    shutil.copy2(MASTER,OUT/'persona_01_before_polish.blend')
    baseline={'city_geometry':geometry_snapshot(city.all_objects),'hub_camera':camera_snapshot(bpy.data.objects['HUB.01 | Room']),
              'unrelated_objects':original_snapshot([o.name for o in bpy.data.objects if o not in set(root.all_objects)])}
    (OUT/'baseline.json').write_text(json.dumps(baseline,ensure_ascii=False),encoding='utf-8')
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
def node(ns,kind,name):
    n=ns.get(name) or ns.new(kind);n.name=name;return n
def concrete(name,base,contrast,coarse_scale,fine_scale,distance,strength,fade_end):
    m=bpy.data.materials[name];m.diffuse_color=(*base,1);ns=m.node_tree.nodes;ls=m.node_tree.links;bs=ns['Principled BSDF']
    broad=ns['Surface — broad tonal variation'];broad.inputs['Scale'].default_value=coarse_scale;broad.inputs['Detail'].default_value=2
    drift=node(ns,'ShaderNodeVectorMath','Concrete — vertical casting variation');drift.operation='MULTIPLY';drift.inputs[1].default_value=(1,1,.28)
    ls.new(ns['Surface — world coordinates'].outputs['Position'],drift.inputs[0]);ls.new(drift.outputs['Vector'],broad.inputs['Vector'])
    fine=ns['Surface — shallow grain'];fine.inputs['Scale'].default_value=fine_scale;fine.inputs['Detail'].default_value=2
    ramp=ns['Surface — restrained charcoal tones'].color_ramp
    ramp.elements[0].color=tuple(v*(1-contrast) for v in base)+(1,);ramp.elements[1].color=tuple(v*(1+contrast) for v in base)+(1,)
    rough=ns['Surface — varied roughness'];rough.inputs['To Min'].default_value=.78;rough.inputs['To Max'].default_value=.94
    bump=ns['Surface — subtle relief'];bump.inputs['Distance'].default_value=distance
    cam=node(ns,'ShaderNodeCameraData','Surface — camera distance')
    fade=node(ns,'ShaderNodeMapRange','Surface — filtered distant grain');fade.interpolation_type='SMOOTHERSTEP'
    fade.inputs['From Min'].default_value=20;fade.inputs['From Max'].default_value=fade_end
    fade.inputs['To Min'].default_value=strength;fade.inputs['To Max'].default_value=.015
    ls.new(cam.outputs['View Distance'],fade.inputs['Value']);ls.new(fade.outputs['Result'],bump.inputs['Strength'])
    bs.inputs['Specular IOR Level'].default_value=.22
    m['surface_style']='Restrained concrete: metre-scale tonal drift, millimetre pores, distance-filtered bump'
concrete('CITY3 | Close wall charcoal',(.10,.115,.135),.14,.35,48,.0045,.28,100)
concrete('CITY3 | Matte charcoal architecture',(.105,.116,.135),.21,.18,3.5,.006,.17,180)

near=bpy.data.materials['CITY3 | Close wall charcoal'].node_tree;ns=near.nodes;ls=near.links
grain=node(ns,'ShaderNodeMapRange','Concrete — subtle pore tone');grain.inputs['From Min'].default_value=.15;grain.inputs['From Max'].default_value=.85
grain.inputs['To Min'].default_value=.9;grain.inputs['To Max'].default_value=1.06
ls.new(ns['Surface — shallow grain'].outputs['Fac'],grain.inputs['Value'])
mix=node(ns,'ShaderNodeMixRGB','Concrete — mineral tone');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
ls.new(ns['Surface — restrained charcoal tones'].outputs['Color'],mix.inputs[1]);ls.new(grain.outputs['Result'],mix.inputs[2]);ls.new(mix.outputs['Color'],ns['Principled BSDF'].inputs['Base Color'])

# Damp asphalt under a thin, patchy water coat. Both layers use real world scale.
m=bpy.data.materials['CITY3 | Dark quiet ground'];ns=m.node_tree.nodes;ls=m.node_tree.links;bs=ns['Principled BSDF']
base=(.016,.021,.027);m.diffuse_color=(*base,1)
ramp=ns['Surface — restrained charcoal tones'].color_ramp
ramp.elements[0].color=tuple(v*.90 for v in base)+(1,);ramp.elements[1].color=tuple(v*1.1 for v in base)+(1,)
broad=ns['Surface — broad tonal variation'];broad.inputs['Scale'].default_value=.24;broad.inputs['Detail'].default_value=2
rough=ns['Surface — varied roughness'];rough.inputs['To Min'].default_value=.62;rough.inputs['To Max'].default_value=.82
fine=ns['Surface — shallow grain'];fine.inputs['Scale'].default_value=38;fine.inputs['Detail'].default_value=2
bump=ns['Surface — subtle relief'];bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=.0018
bs.inputs['Specular IOR Level'].default_value=.24;bs.inputs['Coat IOR'].default_value=1.333
wet=node(ns,'ShaderNodeMapRange','Asphalt — patchy water coverage');wet.interpolation_type='SMOOTHERSTEP'
wet.inputs['From Min'].default_value=.27;wet.inputs['From Max'].default_value=.73;wet.inputs['To Min'].default_value=.22;wet.inputs['To Max'].default_value=.85
ls.new(broad.outputs['Fac'],wet.inputs['Value']);ls.new(wet.outputs['Result'],bs.inputs['Coat Weight'])
water_rough=node(ns,'ShaderNodeMapRange','Asphalt — water film roughness')
water_rough.inputs['From Min'].default_value=.27;water_rough.inputs['From Max'].default_value=.73
water_rough.inputs['To Min'].default_value=.16;water_rough.inputs['To Max'].default_value=.06
ls.new(broad.outputs['Fac'],water_rough.inputs['Value']);ls.new(water_rough.outputs['Result'],bs.inputs['Coat Roughness'])
ripples=node(ns,'ShaderNodeTexNoise','Asphalt — shallow water irregularity');ripples.inputs['Scale'].default_value=4.5;ripples.inputs['Detail'].default_value=2
ls.new(ns['Surface — world coordinates'].outputs['Position'],ripples.inputs['Vector'])
water_bump=node(ns,'ShaderNodeBump','Asphalt — water film normal');water_bump.inputs['Strength'].default_value=.18;water_bump.inputs['Distance'].default_value=.0012
ls.new(ripples.outputs['Fac'],water_bump.inputs['Height']);ls.new(water_bump.outputs['Normal'],bs.inputs['Coat Normal'])
m['surface_style']='Dark rough asphalt with patchy thin water coat and a separate restrained water normal'

# Bright source cores are independent of the general exposure and fog fill.
bpy.data.materials['CITY3 | Cold white city source'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=420
powers={'Cube.018':553017.4,'Cube.019':14707079.,'Cube.020':553017.5,'Cube.021':2188600.3}
for source,power in powers.items():
    light=bpy.data.lights['CITY3 | Radiance from '+source];light.energy=power
    light.specular_factor=.025 if source=='Cube.019' else .65 if source in ['Cube.018','Cube.020'] else .45
bpy.data.lights['CITY3 | Street shaft from Cube.018'].energy=1250000
bpy.data.lights['CITY3 | Street shaft from Cube.021'].energy=2200000
glow=next(n for n in s.compositing_node_group.nodes if n.type=='GLARE')
glow.inputs['Strength'].default_value=.45;glow.inputs['Threshold'].default_value=2;glow.inputs['Size'].default_value=.6
s.render.engine='BLENDER_EEVEE';s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.eevee.use_raytracing=True;s.eevee.ray_tracing_options.resolution_scale='2';s.eevee.ray_tracing_options.screen_trace_quality=.25
s.eevee.ray_tracing_options.use_denoise=True;s.eevee.ray_tracing_options.denoise_spatial=True;s.eevee.ray_tracing_options.denoise_temporal=True;s.eevee.ray_tracing_options.denoise_bilateral=True
s.render.pixel_aspect_x=1;s.render.pixel_aspect_y=1;s.render.use_compositing=True
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
s.render.filepath='//../Artifacts/FashionPolish/persona_city_final.png'
s['visual_polish_revision']='2026-11-17: native Fashion startup, restrained concrete and wet asphalt film, bright source cores'
assert geometry_snapshot(city.all_objects)==baseline['city_geometry']
assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==baseline['hub_camera']
assert camera_snapshot(s.camera)==baseline['hub_camera']
hierarchy.organize()
for area in bpy.context.window.screen.areas:
    if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
hierarchy.check()
t=bpy.data.texts.get('Fashion | Final material and render polish.py') or bpy.data.texts.new('Fashion | Final material and render polish.py')
t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('POLISH_SAVED',flush=True)
