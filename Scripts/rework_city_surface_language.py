"""World-anchored readable concrete, broken wet asphalt, source-local radiance.
No geometry, camera, animation or library asset modifications.
"""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,shutil,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionSurfaceRevision';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import original_snapshot
import organize_blender_hierarchy as hierarchy
p=argparse.ArgumentParser();p.add_argument('--save',action='store_true');p.add_argument('--label',default='preview');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
MASTER=PERSONA_MASTER
bpy.context.window.scene=bpy.data.scenes['01 | HUB'];bpy.context.view_layer.update()
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | Fashion City'];city=bpy.data.collections['CITY3 | Urban blockout']
if not (OUT/'baseline.json').exists():
    shutil.copy2(MASTER,OUT/'persona_01_before_surface_revision.blend')
    b={'city_geometry':geometry_snapshot(city.all_objects),'hub_camera':camera_snapshot(bpy.data.objects['HUB.01 | Room']),
       'unrelated_objects':original_snapshot([o.name for o in bpy.data.objects if o not in set(root.all_objects)])}
    (OUT/'baseline.json').write_text(json.dumps(b,ensure_ascii=False),encoding='utf-8')
b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))

def build(name):
    m=bpy.data.materials[name]
    assert not any(o not in set(root.all_objects) and o.type=='MESH' and m.name in o.data.materials for o in bpy.data.objects)
    m.use_nodes=True;m.node_tree.nodes.clear()
    return m,m.node_tree.nodes,m.node_tree.links
def node(ns,kind,name,x=0,y=0):
    n=ns.new(kind);n.name=name;n.label=name;n.location=(x,y);return n
def noise(ns,ls,pos,name,scales,detail=3,x=-900,y=0):
    v=node(ns,'ShaderNodeVectorMath',name+' | world scale',x-200,y);v.operation='MULTIPLY';v.inputs[1].default_value=scales;ls.new(pos,v.inputs[0])
    n=node(ns,'ShaderNodeTexNoise',name,x,y);n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.68
    ls.new(v.outputs['Vector'],n.inputs['Vector']);return n.outputs['Fac']
def ramp(ns,ls,src,name,points,x=0,y=0):
    n=node(ns,'ShaderNodeValToRGB',name,x,y);r=n.color_ramp;r.interpolation='EASE'
    for i,(p,c) in enumerate(points):
        e=r.elements[i] if i<2 else r.elements.new(p);e.position=p;e.color=(*c,1)
    ls.new(src,n.inputs[0]);return n.outputs['Color']
def maprange(ns,ls,src,name,lo,hi,outlo,outhi,x=0,y=0):
    n=node(ns,'ShaderNodeMapRange',name,x,y);n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi;n.inputs['To Min'].default_value=outlo;n.inputs['To Max'].default_value=outhi
    ls.new(src,n.inputs['Value']);return n.outputs['Result']
def mix(ns,ls,a,b,name,fac,mode='MULTIPLY',x=0,y=0):
    n=node(ns,'ShaderNodeMixRGB',name,x,y);n.blend_type=mode;n.inputs[0].default_value=fac;ls.new(a,n.inputs[1]);ls.new(b,n.inputs[2]);return n.outputs[0]
def bump(ns,ls,height,name,strength,distance,normal=None,x=300,y=0):
    n=node(ns,'ShaderNodeBump',name,x,y);n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=distance
    ls.new(height,n.inputs['Height'])
    if normal is not None:ls.new(normal,n.inputs['Normal'])
    return n.outputs['Normal']

def concrete(name,near=False):
    m,ns,ls=build(name);geo=node(ns,'ShaderNodeNewGeometry','World coordinates',-1400,0)
    pos=geo.outputs['Position']
    coarse=noise(ns,ls,pos,'Long mineral run-off',(.65,.65,.16) if near else (.36,.36,.014),3,-1000,650)
    casting=noise(ns,ls,pos,'Vertical casting grain',(8,8,4) if near else (2.2,2.2,.10),3,-1000,300)
    pores=noise(ns,ls,pos,'Fine aggregate',(30,30,30) if near else (5,5,2),3,-1000,-100)
    longtones=ramp(ns,ls,coarse,'Persistent large-scale mineral tone',[(.22,(.022,.027,.033)),(.78,(.19,.215,.245))],-600,650)
    grain=maprange(ns,ls,casting,'Visible vertical fibres',.30,.70,.40 if near else .16,1.45 if near else 1.95,-600,300)
    color=mix(ns,ls,longtones,grain,'Concrete tonal layers',.65 if near else 1,x=-280,y=550)
    poretones=maprange(ns,ls,pores,'Aggregate tone',.26,.74,.40 if near else .45,1.4 if near else 1.3,-600,-100)
    color=mix(ns,ls,color,poretones,'Concrete mineral surface',.65 if near else .5,x=0,y=500)
    normal=bump(ns,ls,casting,'Casting relief',.38,.009 if near else .09,x=-250,y=100)
    normal=bump(ns,ls,pores,'Aggregate relief',.4,.005 if near else .016,normal,x=0,y=100)
    rough=maprange(ns,ls,casting,'Matte concrete roughness',.2,.8,.7,.94,-250,-200)
    if near:
        # Sparse cast-panel joints are material relief, with no added geometry.
        xyz=node(ns,'ShaderNodeSeparateXYZ','Cast panel world axes',-1000,-550);ls.new(pos,xyz.inputs[0])
        masks=[]
        for axis,period in [('X',4.2),('Z',2.8)]:
            div=node(ns,'ShaderNodeMath','Panel '+axis+' spacing',-750,-600 if axis=='X' else -850);div.operation='DIVIDE';div.inputs[1].default_value=period;ls.new(xyz.outputs[axis],div.inputs[0])
            frac=node(ns,'ShaderNodeMath','Panel '+axis+' joint phase',-550,div.location.y);frac.operation='PINGPONG';frac.inputs[1].default_value=.5;ls.new(div.outputs[0],frac.inputs[0])
            mask=maprange(ns,ls,frac.outputs[0],'Soft '+axis+' casting joint',.001,.005,.42,1,-350,div.location.y);masks.append(mask)
        seam=mix(ns,ls,masks[0],masks[1],'Cast joint intersections',1,x=-100,y=-550)
        color=mix(ns,ls,color,seam,'Concrete with recessed casting joints',.65,x=200,y=650)
        normal=bump(ns,ls,seam,'Recessed casting joints',.5,.005,normal,x=200,y=-300)
    bs=node(ns,'ShaderNodeBsdfPrincipled','Concrete',500,450);ls.new(color,bs.inputs['Base Color']);ls.new(rough,bs.inputs['Roughness']);ls.new(normal,bs.inputs['Normal']);bs.inputs['Specular IOR Level'].default_value=.27
    out=node(ns,'ShaderNodeOutputMaterial','Material Output',750,450);ls.new(bs.outputs[0],out.inputs['Surface'])
    m.diffuse_color=(.08,.095,.11,1);m['surface_style']='World-anchored multiscale mineral streaks; macro albedo remains visible at distance; no camera-facing texture projection'

concrete('CITY3 | Close wall charcoal',True)
concrete('CITY3 | Matte charcoal architecture')

m,ns,ls=build('CITY3 | Dark quiet ground');geo=node(ns,'ShaderNodeNewGeometry','World coordinates',-1400,0);pos=geo.outputs['Position']
patch=noise(ns,ls,pos,'Wet and drying asphalt',(.75,.75,.75),3,-1000,700)
undulation=noise(ns,ls,pos,'Broken shallow water',(6,6,6),3,-1000,350)
gravel=noise(ns,ls,pos,'Asphalt aggregate',(95,95,95),2,-1000,0)
color=ramp(ns,ls,patch,'Wet asphalt mineral tone',[(.24,(.012,.016,.021)),(.76,(.045,.052,.063))],-600,700)
grain=maprange(ns,ls,gravel,'Exposed aggregate tone',.24,.76,.32,1.7,-600,0)
color=mix(ns,ls,color,grain,'Mineral asphalt surface',.75,x=-100,y=700)
normal=bump(ns,ls,undulation,'Uneven asphalt surface',.7,.016,x=-400,y=350)
normal=bump(ns,ls,gravel,'Broken aggregate relief',.45,.0028,normal,x=-100,y=300)
rough=maprange(ns,ls,patch,'Wet asphalt roughness',.25,.75,.32,.68,-400,-150)
water=maprange(ns,ls,patch,'Intermittent water film',.38,.62,.85,.04,-400,-400)
coatrough=maprange(ns,ls,undulation,'Rough water surface',.2,.8,.08,.19,-100,-300)
bs=node(ns,'ShaderNodeBsdfPrincipled','Wet asphalt',400,650);ls.new(color,bs.inputs['Base Color']);ls.new(rough,bs.inputs['Roughness']);ls.new(normal,bs.inputs['Normal']);ls.new(normal,bs.inputs['Coat Normal'])
ls.new(water,bs.inputs['Coat Weight']);ls.new(coatrough,bs.inputs['Coat Roughness']);bs.inputs['Coat IOR'].default_value=1.333;bs.inputs['Specular IOR Level'].default_value=.4
out=node(ns,'ShaderNodeOutputMaterial','Material Output',750,650);ls.new(bs.outputs[0],out.inputs['Surface']);m.diffuse_color=(.025,.03,.038,1)
m['surface_style']='Rough aggregate and irregular wet patches; water follows asphalt relief; broken highlights without smooth mirrored building silhouettes'

# Local bright cores and optical scatter; no global exposure boost.
bpy.data.materials['CITY3 | Cold white city source'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=6000
bpy.data.lights['CITY3 | Diffuse sky return'].energy=.65
bpy.data.lights['CITY3 | Street shaft from Cube.018'].energy=1250000
bpy.data.lights['CITY3 | Street shaft from Cube.021'].energy=2200000
for key in ['Cube.018','Cube.020','Cube.021']:
    bpy.data.lights['CITY3 | Radiance from '+key].volume_factor=1.3
fog=bpy.data.materials['CITY3 | Distance extinction'].node_tree
fog.nodes['Depth density — clear foreground to lost skyline'].inputs['To Min'].default_value=.004
fog.nodes['Cold scattering without self illumination'].inputs['Anisotropy'].default_value=.25
ns=s.compositing_node_group.nodes;ls=s.compositing_node_group.links
glow=ns['Glare'];glow.inputs['Strength'].default_value=1.05;glow.inputs['Threshold'].default_value=1.5;glow.inputs['Size'].default_value=.75
outer=ns.get('Source-only wide optical scatter') or ns.new('CompositorNodeGlare');outer.name='Source-only wide optical scatter'
outer.inputs['Type'].default_value='Fog Glow';outer.inputs['Quality'].default_value='High';outer.inputs['Threshold'].default_value=7;outer.inputs['Strength'].default_value=.55;outer.inputs['Size'].default_value=1
ls.new(glow.outputs['Image'],outer.inputs['Image']);ls.new(outer.outputs['Image'],ns['Group Output'].inputs['Image'])
s.eevee.use_volumetric_shadows=True
s.render.filepath='//../Artifacts/FashionSurfaceRevision/persona_city_final.png'
s['visual_surface_revision']='2026-11-17: readable vertical concrete mineral structure, broken wet aggregate, strong source-local glare'
assert geometry_snapshot(city.all_objects)==b['city_geometry'];assert camera_snapshot(s.camera)==b['hub_camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub_camera']
if args.save:
    t=bpy.data.texts.get('Fashion | Surface language revision.py') or bpy.data.texts.new('Fashion | Surface language revision.py');t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('SURFACE_REVISION_SAVED',flush=True)
else:
    s.render.filepath=str(OUT/(args.label+'.png'));bpy.ops.render.render(write_still=True)
    print('SURFACE_PREVIEW '+s.render.filepath,flush=True)
