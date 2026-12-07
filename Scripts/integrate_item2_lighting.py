"""Local filmed-character integration and editable fog controls. Still render only."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,math,shutil
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Integration';MASTER=PERSONA_MASTER
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;assert s.name=='Fashion | City';s.frame_set(223);bpy.context.view_layer.update()
b=json.loads((OUT/'inspection.json').read_text(encoding='utf-8'));assert camera_snapshot(s.camera)==b['camera']
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
backup=OUT/'persona_01_before_integration.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
o=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];col=bpy.data.collections['FH | ITEM2 filmed character']
mat=o.active_material;archive=mat.copy();archive.name='ARCHIVE | ITEM2 initial flat lighting';archive.use_fake_user=True
nt=mat.node_tree;n=nt.nodes;l=nt.links;tex=n['Native RGBA · 573 frames'];bs=n['Footage and city light'];tint=n['Cold city spill']
bs.inputs['Emission Strength'].default_value=.055
bs.inputs['Sheen Weight'].default_value=.16;bs.inputs['Sheen Roughness'].default_value=.8
n['Wardrobe saturation'].inputs['Saturation'].default_value=.48
# Restore dark fold detail, while retaining highlights from the recorded garment.
gamma=n.new('ShaderNodeGamma');gamma.name='Fabric contrast — keep deep folds';gamma.inputs['Gamma'].default_value=1.18;gamma.location=(-100,280);l.new(tint.outputs[0],gamma.inputs['Color']);l.new(gamma.outputs[0],bs.inputs['Base Color']);l.new(gamma.outputs[0],bs.inputs['Emission Color'])
coord=n.new('ShaderNodeTexCoord');coord.name='Footage coordinates';coord.location=(-1450,-100)
sep=n.new('ShaderNodeSeparateXYZ');sep.location=(-1220,-100);l.new(coord.outputs['UV'],sep.inputs[0])
def mathnode(name,op,a,bval=None):
    q=n.new('ShaderNodeMath');q.name=name;q.operation=op
    if hasattr(a,'node'):l.new(a,q.inputs[0])
    else:q.inputs[0].default_value=a
    if bval is not None:
        if hasattr(bval,'node'):l.new(bval,q.inputs[1])
        else:q.inputs[1].default_value=bval
    return q.outputs[0]
# A broad normal field gives the photographed figure a soft lighting response across its width.
# It is shading only: UVs, silhouette and the source footage remain unaltered.
x=mathnode('Body normal centre','SUBTRACT',sep.outputs['X'],.48)
x=mathnode('Body normal width','MULTIPLY',x,2.1)
cl=n.new('ShaderNodeClamp');cl.inputs['Min'].default_value=-.64;cl.inputs['Max'].default_value=.64;l.new(x,cl.inputs['Value']);x=cl.outputs[0]
x2=mathnode('Normal x squared','MULTIPLY',x,x);z=mathnode('Normal forward squared','SUBTRACT',1,x2);z=mathnode('Normal forward','SQRT',z)
right=Vector((s.camera.matrix_world[0][0],s.camera.matrix_world[1][0],0)).normalized();front=Vector((right.y,-right.x,0))
rs=n.new('ShaderNodeVectorMath');rs.operation='SCALE';rs.inputs[0].default_value=right;l.new(x,rs.inputs['Scale'])
fs=n.new('ShaderNodeVectorMath');fs.operation='SCALE';fs.inputs[0].default_value=front;l.new(z,fs.inputs['Scale'])
normal=n.new('ShaderNodeVectorMath');normal.operation='ADD';l.new(rs.outputs[0],normal.inputs[0]);l.new(fs.outputs[0],normal.inputs[1])
bw=n.new('ShaderNodeRGBToBW');bw.name='Recorded fabric relief';l.new(tex.outputs['Color'],bw.inputs[0])
bump=n.new('ShaderNodeBump');bump.name='Fine cloth relief — no geometry displacement';bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.006;l.new(bw.outputs[0],bump.inputs['Height']);l.new(normal.outputs[0],bump.inputs['Normal']);l.new(bump.outputs[0],bs.inputs['Normal'])
# A narrow inward light wrap follows the animated matte. It is not a full white outline.
offset=n.new('ShaderNodeVectorMath');offset.operation='ADD';offset.inputs[1].default_value=(-.006,.002,0);l.new(coord.outputs['UV'],offset.inputs[0])
edge=n.new('ShaderNodeTexImage');edge.name='Animated matte — opening-facing edge';edge.image=tex.image;edge.extension='CLIP';edge.interpolation='Linear';l.new(offset.outputs[0],edge.inputs['Vector'])
for key in ['frame_start','frame_duration','frame_offset','use_auto_refresh','use_cyclic']:setattr(edge.image_user,key,getattr(tex.image_user,key))
edge_mask=mathnode('Inward light wrap','SUBTRACT',tex.outputs['Alpha'],edge.outputs['Alpha']);edge_mask.node.use_clamp=True
wrap=mathnode('Subtle scattered edge radiance','MULTIPLY',edge_mask,.12)
strength=mathnode('Photographic fill plus edge','ADD',wrap,.055);l.new(strength,bs.inputs['Emission Strength'])
mat['integration']='Reduced self-light; broad directional normals, shallow fabric relief, narrow animated opening-side wrap and real soft bounce.'
# A large local bounce compensates for the missing indirect city light in Eevee.
name='FH ITEM2 | Soft return from city openings';data=bpy.data.lights.new(name,'AREA');light=bpy.data.objects.new(name,data);col.objects.link(light)
centre=sum((o.matrix_world@v.co for v in o.data.vertices),Vector())/4
light.location=centre-right*3+front*1+Vector((0,0,1.7));target=centre+Vector((0,0,.1));light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
data.energy=180;data.shape='RECTANGLE';data.size=3;data.size_y=4;data.color=(.76,.86,1);data.volume_factor=.035;data.specular_factor=.25;data.use_shadow=True
light['purpose']='Soft indirect return from the illuminated city, providing foreground shape and a real diffuse shadow.'

# Keep the existing fog field numerically equivalent, expose its controls and make G/S useful.
fog=bpy.data.objects['CITY3 | Bounded atmospheric medium'];fm=fog.active_material;old=fm.copy();old.name='ARCHIVE | CITY3 fog before artist controls';old.use_fake_user=True
control=bpy.data.objects.new('CITY3 | Fog control — move and scale',None);bpy.data.collections['CITY3 | Atmosphere and lighting'].objects.link(control);control.empty_display_type='ARROWS';control.empty_display_size=2
control['help']='G: move the fog region and density field. S: resize both. Density and heights are separate controls in the volume material.'
matrix=fog.matrix_world.copy();fog.parent=control;fog.matrix_world=matrix
g=bpy.data.node_groups.new('CITY3 | Fog — artist controls','ShaderNodeTree')
def socket(name,typ,default=None,lo=None,hi=None):
    q=g.interface.new_socket(name=name,in_out='INPUT',socket_type=typ)
    if default is not None:q.default_value=default
    if lo is not None:q.min_value=lo
    if hi is not None:q.max_value=hi
    return q
socket('Координаты','NodeSocketVector');socket('Общая плотность ×','NodeSocketFloat',1,0,5)
socket('Дымка вдали: начало, м','NodeSocketFloat',20,0,1000);socket('Дымка вдали: глубина, м','NodeSocketFloat',300,1,1500)
socket('Базовая плотность','NodeSocketFloat',.004,0,.5);socket('Дальняя плотность','NodeSocketFloat',.018,0,.5)
socket('Туман у земли','NodeSocketFloat',.04,0,.5);socket('Высота тумана, м','NodeSocketFloat',14,.1,200)
socket('Ближняя дымка','NodeSocketFloat',.1,0,.5);socket('Ближняя дымка: начало, м','NodeSocketFloat',3,0,500);socket('Ближняя дымка: конец, м','NodeSocketFloat',26,.1,500);socket('Высота ближней дымки, м','NodeSocketFloat',6,.1,100)
socket('Цвет воздуха','NodeSocketColor',(.75,.8,.88,1));socket('Рассеяние к свету','NodeSocketFloat',.4,-.8,.8)
g.interface.new_socket(name='Объём',in_out='OUTPUT',socket_type='NodeSocketShader')
gn=g.nodes;gl=g.links;inp=gn.new('NodeGroupInput');inp.location=(-800,0);out=gn.new('NodeGroupOutput');out.location=(900,0)
zz=gn.new('ShaderNodeSeparateXYZ');gl.new(inp.outputs['Координаты'],zz.inputs[0]);dot=gn.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(-.4181044,.9083989,0);gl.new(inp.outputs['Координаты'],dot.inputs[0])
def mapped(name,value,a,b,c,d):
    q=gn.new('ShaderNodeMapRange');q.name=name;q.interpolation_type='SMOOTHERSTEP';q.clamp=True;gl.new(value,q.inputs['Value'])
    for key,v in [('From Min',a),('From Max',b),('To Min',c),('To Max',d)]:
        if isinstance(v,str):gl.new(inp.outputs[v],q.inputs[key])
        else:q.inputs[key].default_value=v
    return q.outputs['Result']
depth=mapped('Distance extinction',dot.outputs['Value'],'Дымка вдали: начало, м','Дымка вдали: глубина, м','Базовая плотность','Дальняя плотность')
ground=mapped('Ground layer',zz.outputs['Z'],0,'Высота тумана, м','Туман у земли',0)
near=mapped('Near distance',dot.outputs['Value'],'Ближняя дымка: начало, м','Ближняя дымка: конец, м','Ближняя дымка',0)
height=mapped('Near height',zz.outputs['Z'],0,'Высота ближней дымки, м',1,0)
def gm(op,a,b):
    q=gn.new('ShaderNodeMath');q.operation=op;gl.new(a,q.inputs[0]);gl.new(b,q.inputs[1]);return q.outputs[0]
density=gm('MULTIPLY',gm('ADD',gm('ADD',depth,ground),gm('MULTIPLY',near,height)),inp.outputs['Общая плотность ×'])
v=gn.new('ShaderNodeVolumePrincipled');v.name='Physical scattering — no emission';v.location=(620,0);gl.new(density,v.inputs['Density']);gl.new(inp.outputs['Цвет воздуха'],v.inputs['Color']);gl.new(inp.outputs['Рассеяние к свету'],v.inputs['Anisotropy']);v.inputs['Emission Strength'].default_value=0;gl.new(v.outputs['Volume'],out.inputs['Объём'])
fnt=fm.node_tree;fnt.nodes.clear();c=fnt.nodes.new('ShaderNodeTexCoord');c.name='Coordinates relative to fog control';c.object=control;c.location=(-440,0)
group=fnt.nodes.new('ShaderNodeGroup');group.node_tree=g;group.name='FOG CONTROLS';group.label='Туман: плотность, высота, дальность';group.location=(-150,0);group.width=330
mo=fnt.nodes.new('ShaderNodeOutputMaterial');mo.location=(300,0);fnt.links.new(c.outputs['Object'],group.inputs['Координаты']);fnt.links.new(group.outputs['Объём'],mo.inputs['Volume'])
fm['help']='Select CITY3 | Fog control — move and scale for G/S. Select volume mesh and open Shading for the exposed density/height controls.'
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture'];assert camera_snapshot(s.camera)==b['camera']
s.render.filepath='//../Artifacts/Item2Integration/persona_item2_integrated.png';s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.media_type='IMAGE'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));bpy.ops.render.render(write_still=True);print('INTEGRATION_STILL_DONE',flush=True)
