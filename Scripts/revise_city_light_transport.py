"""Source-coupled illumination and mineral concrete. Preserve all author geometry."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,shutil,argparse,ast,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionLightTransport';OUT.mkdir(exist_ok=True,parents=True)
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
    shutil.copy2(MASTER,OUT/'persona_01_before_light_transport.blend')
    b={'city_geometry':geometry_snapshot(city.all_objects),'hub_camera':camera_snapshot(bpy.data.objects['HUB.01 | Room']),
       'unrelated_objects':original_snapshot([o.name for o in bpy.data.objects if o not in set(root.all_objects)])}
    (OUT/'baseline.json').write_text(json.dumps(b,ensure_ascii=False),encoding='utf-8')
b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
# Import ONLY pure node helpers, never execute an earlier revision.
tree=ast.parse((ROOT/'Scripts/rework_city_surface_language.py').read_text(encoding='utf-8'))
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['build','node','noise','ramp','maprange','mix','bump']],type_ignores=[]),'<node helpers>','exec'))

# Replace stretched fibres with irregular mineral aggregate and cast-panel variation.
m,ns,ls=build('CITY3 | Matte charcoal architecture')
geo=node(ns,'ShaderNodeNewGeometry','World metric coordinates',-1500,0);pos=geo.outputs['Position']
coarse=noise(ns,ls,pos,'Mineral clouding',(1.4,1.4,1.25),3,-1100,600)
medium=noise(ns,ls,pos,'Uneven cement and aggregate',(5,5,4.5),3,-1100,250)
fine=noise(ns,ls,pos,'Concrete pores',(19,19,19),2,-1100,-150)
color=ramp(ns,ls,coarse,'Concrete mineral colours',[(.24,(.075,.085,.098)),(.76,(.13,.15,.175))],-750,600)
tone=maprange(ns,ls,medium,'Aggregate colour variation',.27,.73,.70,1.3,-750,250)
color=mix(ns,ls,color,tone,'Multiscale mineral concrete',.65,x=-400,y=600)
# Formwork divisions establish an architectural surface scale; irregular tone within them.
xyz=node(ns,'ShaderNodeSeparateXYZ','Panel axes',-1100,-550);ls.new(pos,xyz.inputs[0])
normalabs=node(ns,'ShaderNodeVectorMath','Dominant wall direction',-1400,-800);normalabs.operation='ABSOLUTE';ls.new(geo.outputs['Normal'],normalabs.inputs[0])
nxyz=node(ns,'ShaderNodeSeparateXYZ','Wall normal axes',-1200,-800);ls.new(normalabs.outputs[0],nxyz.inputs[0])
sel=node(ns,'ShaderNodeMath','Use perpendicular panel coordinate',-1000,-800);sel.operation='GREATER_THAN';ls.new(nxyz.outputs['X'],sel.inputs[0]);ls.new(nxyz.outputs['Y'],sel.inputs[1])
axis=node(ns,'ShaderNodeMixRGB','Panel horizontal coordinate',-800,-550);ls.new(sel.outputs[0],axis.inputs[0]);ls.new(xyz.outputs['X'],axis.inputs[1]);ls.new(xyz.outputs['Y'],axis.inputs[2])
masks=[]
for label,coord,period in [('Width',axis.outputs[0],5.4),('Height',xyz.outputs['Z'],7.5)]:
    div=node(ns,'ShaderNodeMath',label+' formwork spacing',-600,-600 if label=='Width' else -850);div.operation='DIVIDE';ls.new(coord,div.inputs[0]);div.inputs[1].default_value=period
    ping=node(ns,'ShaderNodeMath',label+' joint',-400,div.location.y);ping.operation='PINGPONG';ping.inputs[1].default_value=.5;ls.new(div.outputs[0],ping.inputs[0])
    masks.append(maprange(ns,ls,ping.outputs[0],label+' shallow joint',.001,.009,.64,1,-200,div.location.y))
seam=mix(ns,ls,masks[0],masks[1],'Formwork joints',1,x=0,y=-500)
color=mix(ns,ls,color,seam,'Concrete architectural finish',.7,x=0,y=550)
cells=node(ns,'ShaderNodeVectorMath','Formwork panel coordinates',-800,-1150);cells.operation='DIVIDE';cells.inputs[1].default_value=(5.4,5.4,7.5);ls.new(pos,cells.inputs[0])
floor=node(ns,'ShaderNodeVectorMath','One tone per cast panel',-600,-1150);floor.operation='FLOOR';ls.new(cells.outputs[0],floor.inputs[0])
rand=node(ns,'ShaderNodeTexWhiteNoise','Concrete batch differences',-400,-1150);ls.new(floor.outputs[0],rand.inputs['Vector'])
batch=maprange(ns,ls,rand.outputs['Value'],'Restrained cast-batch tone',0,1,.82,1.15,-200,-1150)
color=mix(ns,ls,color,batch,'Architectural cast concrete',.65,x=200,y=650)
normal=bump(ns,ls,medium,'Cement relief',.32,.018,x=-400,y=120)
normal=bump(ns,ls,fine,'Aggregate micro relief',.32,.008,normal,x=0,y=120)
rough=maprange(ns,ls,medium,'Matte mineral roughness',.2,.8,.72,.94,0,-150)
bs=node(ns,'ShaderNodeBsdfPrincipled','Concrete',400,500);bs.inputs['Specular IOR Level'].default_value=.28
ls.new(color,bs.inputs['Base Color']);ls.new(normal,bs.inputs['Normal']);ls.new(rough,bs.inputs['Roughness'])
out=node(ns,'ShaderNodeOutputMaterial','Material Output',800,500);ls.new(bs.outputs[0],out.inputs['Surface'])
m['surface_style']='Metric mineral aggregate and large casting panels; no stretched stripe coordinates'

# Each area is put in front of the actual city-facing emitting surface envelope.
powers={'Cube.018':4200000,'Cube.019':30000000,'Cube.020':3200000,'Cube.021':8500000}
light_report=[]
original=json.loads((ROOT/'Artifacts/FashionAtmosphere/source_lights.json').read_text(encoding='utf-8'))
for entry in original:
    source=bpy.data.objects[entry['source']];ob=bpy.data.objects[entry['object']];data=ob.data
    n=Vector(entry['normal']);base=Vector(entry['position']);pts=[]
    nm=source.matrix_world.to_3x3().inverted().transposed()
    for poly in source.data.polygons:
        mat=source.data.materials[poly.material_index]
        if mat and mat.name.startswith('CITY3 | Cold white') and (nm@poly.normal).normalized().dot(n)>.88:
            pts.extend(source.matrix_world@source.data.vertices[i].co for i in poly.vertices)
    shift=max(v.dot(n) for v in pts)-base.dot(n)+.8
    ob.location=base+n*shift
    data.energy=powers[source.name];data.diffuse_factor=1;data.specular_factor=.08 if source.name!='Cube.019' else .025
    data.volume_factor=.16 if source.name=='Cube.019' else .65
    data.use_shadow=True;data.use_shadow_jitter=True;data.use_custom_distance=True;data.cutoff_distance=750
    light_report.append({'name':ob.name,'outward_offset_m':shift,'power':data.energy,'position':list(ob.location)})

# Replace volume-only shafts by source-aligned diffuse/scattering fill.
# Primary areas retain occlusion; these compensate Eevee indirect scattering.
for source,power,target in [('Cube.018',3000000,(-35,45,0)),('Cube.021',4500000,(-65,62,0))]:
    primary=bpy.data.objects['CITY3 | Radiance from '+source];ob=bpy.data.objects['CITY3 | Street shaft from '+source];d=ob.data
    ob.location=primary.location-primary.matrix_world.to_3x3().col[1]*primary.data.size_y*.34
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    d.energy=power;d.spot_size=math.radians(30);d.spot_blend=.72;d.shadow_soft_size=5
    d.use_shadow=False;d.diffuse_factor=.35;d.specular_factor=.05;d.volume_factor=.28
    d.use_custom_distance=True;d.cutoff_distance=700
    ob['purpose']='Source-aligned diffuse and atmospheric fill; primary areas provide architectural shadows'
bpy.data.lights['CITY3 | Diffuse sky return'].energy=.7

# Recessed undercroft sources attached to existing floor undersides.
# The city geometry stays intact; fixtures belong to the lighting collection.
def undercroft(label,support_name,xy,size,power):
    support=bpy.data.objects[support_name]
    bottom=min((support.matrix_world@Vector(c)).z for c in support.bound_box)
    center=Vector((support.matrix_world.translation.x,support.matrix_world.translation.y,bottom-.10))
    name='CITY3 | '+label+' recessed luminaire'
    ob=bpy.data.objects.get(name)
    if ob is None:
        mesh=bpy.data.meshes.new(name);mesh.from_pydata([(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)],[],[tuple(reversed(f)) for f in [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]]);mesh.update()
        ob=bpy.data.objects.new(name,mesh);setup.objects.link(ob)
        ob.data.materials.append(bpy.data.materials['CITY3 | Matte charcoal architecture']);ob.data.materials.append(bpy.data.materials['CITY3 | Cold white city source'])
        ob.data.polygons[0].material_index=1
    ob.location=center;ob.scale=(size[0]/2,size[1]/2,.12);ob.rotation_euler.z=support.matrix_world.to_euler().z
    ob['supported_by']=support_name;ob['purpose']='Recessed luminous underside of an existing elevated floor'
    ln='CITY3 | '+label+' undercroft light';light=bpy.data.objects.get(ln)
    if light is None:
        d=bpy.data.lights.new(ln,'AREA');light=bpy.data.objects.new(ln,d);setup.objects.link(light)
    d=light.data;d.shape='RECTANGLE';d.size=size[0];d.size_y=size[1];d.energy=power;d.color=(.83,.91,1);d.volume_factor=.65;d.diffuse_factor=1;d.specular_factor=.3;d.use_shadow=False;d.use_shadow_jitter=True
    d.use_custom_distance=True;d.cutoff_distance=300
    light.location=center+Vector((0,0,-.24));light.rotation_euler=(0,0,ob.rotation_euler.z)
    light['source_mesh']=ob.name;return light
undercroft('West gallery','CITY3 | B Floor 02',(-130.2,96),(4.8,4),180000)
undercroft('Inner gallery','CITY3 | A Lower occupied link to B',(-38.4,164),(7,4.5),220000)

# Source cores remain rectangular and occluded by actual geometry; bloom is secondary.
em=bpy.data.materials['CITY3 | Cold white city source'].node_tree.nodes['Principled BSDF'];em.inputs['Emission Strength'].default_value=400
# Turn the small exposed cap above the near bridge into the same dark housing.
# This is a world-height aperture mask, not a screen-space patch or geometry move.
mat=bpy.data.materials.get('CITY3 | Cold white shielded opening')
if mat is None:mat=bpy.data.materials['CITY3 | Cold white city source'].copy();mat.name='CITY3 | Cold white shielded opening'
src=bpy.data.objects['Cube.018']
for i,slot in enumerate(src.data.materials):
    if slot and slot.name.startswith('CITY3 | Cold white'):src.data.materials[i]=mat
mn=mat.node_tree.nodes;ml=mat.node_tree.links;mb=mn['Principled BSDF'];mb.inputs['Base Color'].default_value=(.075,.085,.1,1)
gp=mn.get('Aperture world position') or mn.new('ShaderNodeNewGeometry');gp.name='Aperture world position'
gz=mn.get('Aperture height') or mn.new('ShaderNodeSeparateXYZ');gz.name='Aperture height';ml.new(gp.outputs['Position'],gz.inputs[0])
mask=mn.get('Recessed opening height') or mn.new('ShaderNodeMapRange');mask.name='Recessed opening height';mask.inputs['From Min'].default_value=174;mask.inputs['From Max'].default_value=175;mask.inputs['To Min'].default_value=400;mask.inputs['To Max'].default_value=0
ml.new(gz.outputs['Z'],mask.inputs['Value']);ml.new(mask.outputs['Result'],mb.inputs['Emission Strength'])
ns=s.compositing_node_group.nodes;ls=s.compositing_node_group.links
glow=ns['Glare'];glow.inputs['Strength'].default_value=.22;glow.inputs['Threshold'].default_value=3;glow.inputs['Size'].default_value=.35
outer=ns.get('Source-only wide optical scatter')
if outer:ns.remove(outer)
# Fine photographic grain is image-space, never noisy volume density.
coords=ns.get('Film grain pixel coordinates') or ns.new('CompositorNodeImageCoordinates');coords.name='Film grain pixel coordinates';coords.location=(600,-300);ls.new(glow.outputs['Image'],coords.inputs['Image'])
grain=ns.get('Fine monochromatic film grain') or ns.new('ShaderNodeTexWhiteNoise');grain.name='Fine monochromatic film grain';grain.noise_dimensions='4D';grain.location=(800,-300);ls.new(coords.outputs['Pixel'],grain.inputs['Vector'])
grain.inputs['W'].default_value=1;grain.inputs['W'].keyframe_insert('default_value',frame=1)
grain.inputs['W'].default_value=600;grain.inputs['W'].keyframe_insert('default_value',frame=600)
amp=ns.get('Grain amplitude') or ns.new('ShaderNodeMath');amp.name='Grain amplitude';amp.operation='MULTIPLY_ADD';amp.inputs[1].default_value=.07;amp.inputs[2].default_value=.965;amp.location=(1000,-300);ls.new(grain.outputs['Value'],amp.inputs[0])
mixgrain=ns.get('Subtle exposure grain') or ns.new('ShaderNodeMixRGB');mixgrain.name='Subtle exposure grain';mixgrain.blend_type='MULTIPLY';mixgrain.inputs[0].default_value=1;mixgrain.location=(1200,0)
ls.new(glow.outputs['Image'],mixgrain.inputs[1]);ls.new(amp.outputs[0],mixgrain.inputs[2]);ls.new(mixgrain.outputs[0],ns['Group Output'].inputs['Image'])
fog=bpy.data.materials['CITY3 | Distance extinction'].node_tree
fog.nodes['Cold scattering without self illumination'].inputs['Anisotropy'].default_value=.25
s.eevee.use_volumetric_shadows=True
s.frame_set(1)
s.render.filepath='//../Artifacts/FashionLightTransport/persona_city_final.png'
(OUT/'light_changes.json').write_text(json.dumps(light_report,indent=2),encoding='utf-8')
assert geometry_snapshot(city.all_objects)==b['city_geometry'];assert camera_snapshot(s.camera)==b['hub_camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub_camera']
if args.save:
    t=bpy.data.texts.get('Fashion | Coupled city light.py') or bpy.data.texts.new('Fashion | Coupled city light.py');t.clear();t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('LIGHT_TRANSPORT_SAVED',flush=True)
else:
    s.render.filepath=str(OUT/(args.label+'.png'));bpy.ops.render.render(write_still=True);print('LIGHT_PREVIEW '+s.render.filepath,flush=True)
