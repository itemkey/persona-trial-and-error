"""Restrained procedural concrete and damp ground; no geometry or UV changes."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,argparse,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
p=argparse.ArgumentParser();p.add_argument('--save',action='store_true');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1)
if not (OUT/'persona_01_before_surface_texture.blend').exists():shutil.copy2(PERSONA_MASTER,OUT/'persona_01_before_surface_texture.blend')
def node(nodes,kind,name):
    n=nodes.get(name) or nodes.new(kind);n.name=name;return n
def surface(name,base,coarse_scale,fine_scale,contrast,rough_range,bump_strength,bump_distance):
    mat=bpy.data.materials[name];mat.diffuse_color=(*base,1);ns=mat.node_tree.nodes;ls=mat.node_tree.links;bs=ns['Principled BSDF']
    geo=node(ns,'ShaderNodeNewGeometry','Surface — world coordinates')
    broad=node(ns,'ShaderNodeTexNoise','Surface — broad tonal variation');broad.noise_dimensions='3D'
    broad.inputs['Scale'].default_value=coarse_scale;broad.inputs['Detail'].default_value=2;broad.inputs['Roughness'].default_value=.6
    fine=node(ns,'ShaderNodeTexNoise','Surface — shallow grain');fine.noise_dimensions='3D'
    fine.inputs['Scale'].default_value=fine_scale;fine.inputs['Detail'].default_value=2;fine.inputs['Roughness'].default_value=.55
    ls.new(geo.outputs['Position'],broad.inputs['Vector']);ls.new(geo.outputs['Position'],fine.inputs['Vector'])
    ramp=node(ns,'ShaderNodeValToRGB','Surface — restrained charcoal tones')
    ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=tuple(v*(1-contrast) for v in base)+(1,)
    ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=tuple(v*(1+contrast) for v in base)+(1,)
    ls.new(broad.outputs['Fac'],ramp.inputs[0]);ls.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    rough=node(ns,'ShaderNodeMapRange','Surface — varied roughness')
    rough.inputs['From Min'].default_value=.2;rough.inputs['From Max'].default_value=.8
    rough.inputs['To Min'].default_value=rough_range[0];rough.inputs['To Max'].default_value=rough_range[1]
    ls.new(broad.outputs['Fac'],rough.inputs['Value']);ls.new(rough.outputs['Result'],bs.inputs['Roughness'])
    bump=node(ns,'ShaderNodeBump','Surface — subtle relief');bump.inputs['Strength'].default_value=bump_strength;bump.inputs['Distance'].default_value=bump_distance
    ls.new(fine.outputs['Fac'],bump.inputs['Height']);ls.new(bump.outputs['Normal'],bs.inputs['Normal'])
    mat['surface_style']='Restrained procedural grain and roughness, world anchored; no photographic textures or displacement'
surface('CITY3 | Close wall charcoal',(.11,.125,.145),.7,18,.5,(.78,.96),.38,.035)
surface('CITY3 | Matte charcoal architecture',(.105,.116,.135),.27,2.4,.17,(.84,.98),.13,.045)
surface('CITY3 | Dark quiet ground',(.025,.030,.038),.32,3.8,.13,(.29,.51),.22,.014)
if args.save:
    s['surface_revision']='Subtle world-anchored concrete relief and damp-ground roughness; 2026-11-16'
    t=bpy.data.texts.get('Fashion | Restrained surfaces.py') or bpy.data.texts.new('Fashion | Restrained surfaces.py');t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
else:
    s.render.filepath=str(OUT/'surface_preview.png')
    bpy.ops.render.render(write_still=True,scene=s.name)
