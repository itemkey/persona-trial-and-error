"""Refine the CURRENT author-edited light layout: soft transmitted glare and near air."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,shutil,argparse,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionHazeBloom';OUT.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import original_snapshot
import organize_blender_hierarchy as hierarchy
p=argparse.ArgumentParser();p.add_argument('--save',action='store_true');p.add_argument('--label',default='preview');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
MASTER=PERSONA_MASTER
bpy.context.window.scene=bpy.data.scenes['01 | HUB'];bpy.context.view_layer.update()
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | Fashion City'];city=bpy.data.collections['CITY3 | Urban blockout'];setup=bpy.data.collections['CITY3 | Atmosphere and lighting']
if not (OUT/'baseline.json').exists():
    shutil.copy2(MASTER,OUT/'persona_01_before_haze_bloom.blend')
    b={'city_geometry':geometry_snapshot(city.all_objects),'hub_camera':camera_snapshot(bpy.data.objects['HUB.01 | Room']),
       'unrelated_objects':original_snapshot([o.name for o in bpy.data.objects if o not in set(root.all_objects)]),
       'all_light_positions':{o.name:list(o.location) for o in setup.all_objects if o.type=='LIGHT'},
       'people_geometry':geometry_snapshot(bpy.data.collections['FH | Ангелы'].all_objects)}
    (OUT/'baseline.json').write_text(json.dumps(b,ensure_ascii=False),encoding='utf-8')
b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))

# Smooth continuous street air participates in the same volume as the skyline.
fog=bpy.data.materials['CITY3 | Distance extinction'].node_tree;ns=fog.nodes;ls=fog.links
for name in ['Near street air — smooth 3 to 45 metres','Near street air — smooth 3 to 26 metres','Near street air — smooth 0 to 6 metres','Local shallow air','Continuous skyline and near street extinction']:
    if ns.get(name):ns.remove(ns[name])
fog.nodes['Smooth ground fog — 0 to 14 metres'].inputs['To Min'].default_value=.04
fog.nodes['Cold scattering without self illumination'].inputs['Anisotropy'].default_value=.4
# Extra shallow near-street haze falls away before the middle-distance buildings.
# It uses the existing world coordinates, not a character-specific shader trick.
depth=ns['Depth density — clear foreground to lost skyline'].inputs['Value'].links[0].from_socket
height=ns['World height'].outputs['Z']
near=ns.new('ShaderNodeMapRange');near.name='Near street air — smooth 3 to 26 metres';near.interpolation_type='SMOOTHERSTEP';near.clamp=True
near.inputs['From Min'].default_value=3;near.inputs['From Max'].default_value=26
near.inputs['To Min'].default_value=.10;near.inputs['To Max'].default_value=0;ls.new(depth,near.inputs['Value'])
low=ns.new('ShaderNodeMapRange');low.name='Near street air — smooth 0 to 6 metres';low.interpolation_type='SMOOTHERSTEP';low.clamp=True
low.inputs['From Min'].default_value=0;low.inputs['From Max'].default_value=6
low.inputs['To Min'].default_value=1;low.inputs['To Max'].default_value=0;ls.new(height,low.inputs['Value'])
product=ns.new('ShaderNodeMath');product.name='Local shallow air';product.operation='MULTIPLY';ls.new(near.outputs['Result'],product.inputs[0]);ls.new(low.outputs['Result'],product.inputs[1])
add=ns.new('ShaderNodeMath');add.name='Continuous skyline and near street extinction';add.operation='ADD'
ls.new(ns['Distance plus low air'].outputs[0],add.inputs[0]);ls.new(product.outputs[0],add.inputs[1]);ls.new(add.outputs[0],ns['Cold scattering without self illumination'].inputs['Density'])
near.location=(-500,-700);low.location=(-500,-1000);product.location=(-240,-700);add.location=(0,-400)
# Only the existing source-aligned fills are re-aimed, never the author's emitters.
camera=s.camera.matrix_world.translation;forward=Vector((-.4181044,.9083989,0))
target=camera+forward*10+Vector((0,0,2.5))
for ob in setup.all_objects:
    if ob.type=='LIGHT' and ob.name.startswith('CITY3 | Street shaft from '):
        ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
        ob.data.spot_size=math.radians(22);ob.data.spot_blend=.95;ob.data.volume_factor=.14
        ob.data.diffuse_factor=.35;ob.data.specular_factor=.05
        ob['purpose']='Soft forward scattering aligned from existing source toward the near street; illuminates surfaces and air'
for name,factor in [('Cube.019',.20),('Cube.021',.7),('Cube.001',.7)]:
    light=bpy.data.lights.get('CITY3 | Radiance from '+name)
    if light:light.volume_factor=factor

# Moderate source overexposure plus small core diffusion. Existing upper aperture mask stays.
for mat in bpy.data.materials:
    if mat.name=='CITY3 | Cold white city source':mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=3200
    if mat.name=='CITY3 | Cold white shielded opening':mat.node_tree.nodes['Recessed opening height'].inputs['To Min'].default_value=3200
# A copied shielded material carried the old fixed-height cutoff into the author's
# new Cube.022. Give each opening independent falloff measured on its actual lit faces.
import numpy as np
for ob in bpy.data.collections['CITY3 | City Lighters'].all_objects:
    if ob.type!='MESH' or ob.name=='Cube.018':continue
    for slot in ob.material_slots:
        old=slot.material
        if not old or not (old.name in {'CITY3 | Cold white city source','CITY3 | Cold white shielded opening'} or old.name.startswith('CITY3 | Soft aperture ')):continue
        verts=[ob.data.vertices[i].co for p in ob.data.polygons if p.material_index==slot.slot_index for i in p.vertices]
        a=np.array([tuple(v) for v in verts]);lo=a.min(0);hi=a.max(0)
        eig,axis=np.linalg.eigh(np.cov(a[:,:2].T));u=axis[:,-1];project=a[:,:2]@u
        mat=old if old.name.startswith('CITY3 | Soft aperture ') else old.copy();mat.name='CITY3 | Soft aperture '+ob.name;slot.material=mat
        nt=mat.node_tree;n=nt.nodes;l=nt.links;bs=n['Principled BSDF']
        for node in list(n):
            if node.type not in {'BSDF_PRINCIPLED','OUTPUT_MATERIAL'}:n.remove(node)
        pos=n.new('ShaderNodeTexCoord');pos.name='Source-local coordinates — follow the editable emitter'
        sep=n.new('ShaderNodeSeparateXYZ');l.new(pos.outputs['Object'],sep.inputs[0])
        dot=n.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(float(u[0]),float(u[1]),0);l.new(pos.outputs['Object'],dot.inputs[0])
        def falloff(label,socket,minimum,maximum,plateau):
            sub=n.new('ShaderNodeMath');sub.name=label+' centre';sub.operation='SUBTRACT';sub.inputs[1].default_value=(minimum+maximum)/2;l.new(socket,sub.inputs[0])
            ab=n.new('ShaderNodeMath');ab.operation='ABSOLUTE';l.new(sub.outputs[0],ab.inputs[0])
            r=n.new('ShaderNodeMapRange');r.name=label+' soft edge';r.interpolation_type='SMOOTHERSTEP';r.clamp=True
            half=(maximum-minimum)/2;r.inputs['From Min'].default_value=half*plateau;r.inputs['From Max'].default_value=half
            r.inputs['To Min'].default_value=1;r.inputs['To Max'].default_value=0;l.new(ab.outputs[0],r.inputs['Value']);return r.outputs['Result']
        vfall=falloff('Vertical aperture',sep.outputs['Z'],float(lo[2]),float(hi[2]),.05)
        ufall=falloff('Horizontal aperture',dot.outputs['Value'],float(project.min()),float(project.max()),.15)
        mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';l.new(vfall,mul.inputs[0]);l.new(ufall,mul.inputs[1])
        power=n.new('ShaderNodeMath');power.operation='POWER';power.inputs[1].default_value=2;l.new(mul.outputs[0],power.inputs[0])
        strength=n.new('ShaderNodeMath');strength.name='Soft source radiance';strength.operation='MULTIPLY';strength.inputs[1].default_value=3200;l.new(power.outputs[0],strength.inputs[0]);l.new(strength.outputs[0],bs.inputs['Emission Strength'])
        mat['purpose']='Independently editable smooth emitting opening, measured from the current author mesh; no hard copied world-height cutoff'
        pos.location=(-1100,200);sep.location=(-900,300);dot.location=(-900,-250)
        for row,label in [(300,'Vertical aperture'),(-250,'Horizontal aperture')]:
            n[label+' centre'].location=(-700,row);n[label+' soft edge'].location=(-280,row)
        absolute=[node for node in n if node.type=='MATH' and node.operation=='ABSOLUTE']
        for node,row in zip(absolute,[300,-250]):node.location=(-500,row)
        mul.location=(0,200);power.location=(190,200);strength.location=(380,200);bs.location=(600,200)
        next(node for node in n if node.type=='OUTPUT_MATERIAL').location=(900,200)
ns=s.compositing_node_group.nodes;ls=s.compositing_node_group.links;glow=ns['Glare']
glow.inputs['Type'].default_value='Bloom';glow.inputs['Strength'].default_value=1.5;glow.inputs['Threshold'].default_value=.9;glow.inputs['Size'].default_value=.5;glow.inputs['Quality'].default_value='High'
glow.label='Soft aperture overexposure — source-driven bloom'
s.render.filepath='//../Artifacts/FashionHazeBloom/persona_city_final.png'
s['atmosphere_revision']='Forward-scattered aperture light and continuous illuminated near-street haze; current author light layout preserved'
assert geometry_snapshot(city.all_objects)==b['city_geometry'];assert camera_snapshot(s.camera)==b['hub_camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub_camera']
assert geometry_snapshot(bpy.data.collections['FH | Ангелы'].all_objects)==b['people_geometry']
assert all(list(bpy.data.objects[n].location)==p for n,p in b['all_light_positions'].items())
if args.save:
    t=bpy.data.texts.get('Fashion | Soft haze and bloom.py') or bpy.data.texts.new('Fashion | Soft haze and bloom.py');t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('HAZE_BLOOM_SAVED',flush=True)
else:
    s.render.filepath=str(OUT/(args.label+'.png'));bpy.ops.render.render(write_still=True);print('HAZE_PREVIEW '+s.render.filepath,flush=True)
    s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='32'
    bpy.data.images['Render Result'].save_render(str(OUT/(args.label+'.exr')),scene=s)
