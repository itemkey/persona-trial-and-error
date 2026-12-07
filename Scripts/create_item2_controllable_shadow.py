"""Reusable alpha-shadow shader and editable, camera-independent ground silhouette."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,shutil,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/ControllableShadow';MASTER=PERSONA_MASTER
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;bpy.context.view_layer.update();before=json.loads((OUT/'before.json').read_text(encoding='utf-8'))
assert s.name=='Fashion | City' and camera_snapshot(s.camera)==before['camera']
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==before['architecture']
backup=OUT/'persona_01_before_controllable_shadow.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];shadow=bpy.data.objects['FH ITEM2 | Filmed character — right foreground.001']
assert shadow.data.users==1 and shadow.data.shape_keys.users==1
assert bpy.data.node_groups.get('PERSONA | Shadow') is None

# Shader is independent of image names, pixels, geometry and camera.
g=bpy.data.node_groups.new('PERSONA | Shadow','ShaderNodeTree');g.use_fake_user=True
def inp(name,typ,default,lo=None,hi=None,description=''):
    p=g.interface.new_socket(name=name,in_out='INPUT',socket_type=typ);p.default_value=default;p.description=description
    if lo is not None:p.min_value=lo
    if hi is not None:p.max_value=hi
    return p
inp('Маска','NodeSocketFloat',1,0,1,'Alpha любого источника; 1 для непрозрачной геометрии.')
inp('Плотность','NodeSocketFloat',.52,0,1,'Сила затемнения поверхности. 0 — прозрачная тень.')
inp('Цвет','NodeSocketColor',(0,0,0,1),description='Тёмный цвет тени; чёрный сохраняет нейтральное затемнение.')
inp('Ослабление к дальнему краю','NodeSocketFloat',.5,0,1,'Ослабление вдоль UV V от подошв к голове. 0 — одинаковая плотность.')
g.interface.new_socket(name='Тень',in_out='OUTPUT',socket_type='NodeSocketShader')
n=g.nodes;l=g.links;gi=n.new('NodeGroupInput');gi.location=(-660,180);go=n.new('NodeGroupOutput');go.location=(570,100)
uv=n.new('ShaderNodeTexCoord');uv.name='Local UV, no camera projection';uv.location=(-660,-160)
sep=n.new('ShaderNodeSeparateXYZ');sep.location=(-460,-160);l.new(uv.outputs['UV'],sep.inputs[0])
r=n.new('ShaderNodeMapRange');r.name='Smooth sole-to-head distance';r.interpolation_type='SMOOTHERSTEP';r.clamp=True;r.location=(-270,-160)
r.inputs['From Min'].default_value=.08;r.inputs['From Max'].default_value=.95;l.new(sep.outputs['Y'],r.inputs['Value'])
def mathn(name,op,a,b,loc):
    q=n.new('ShaderNodeMath');q.name=name;q.operation=op;q.location=loc
    for i,v in enumerate([a,b]):
        if hasattr(v,'node'):l.new(v,q.inputs[i])
        else:q.inputs[i].default_value=v
    return q.outputs[0]
fade=mathn('Fade amount','MULTIPLY',r.outputs[0],gi.outputs['Ослабление к дальнему краю'],(-50,-140))
fade=mathn('Retain contact density','SUBTRACT',1,fade,(130,-140))
a=mathn('Original soft alpha','MULTIPLY',gi.outputs['Маска'],gi.outputs['Плотность'],(-270,260))
a=mathn('Final opacity','MULTIPLY',a,fade,(130,260));a.node.use_clamp=True
clear=n.new('ShaderNodeBsdfTransparent');clear.location=(120,80)
black=n.new('ShaderNodeBsdfDiffuse');black.name='Matte shadow, no specular or emission';black.location=(120,-360);black.inputs['Roughness'].default_value=1;l.new(gi.outputs['Цвет'],black.inputs['Color'])
mix=n.new('ShaderNodeMixShader');mix.location=(360,100);l.new(a,mix.inputs[0]);l.new(clear.outputs[0],mix.inputs[1]);l.new(black.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],go.inputs['Тень'])
g.asset_mark();g.asset_data.description='Universal transparent silhouette shadow. Connect any alpha mask; Density, Color and UV-distance fade. No camera or source image dependency.'

def material(name,image=None,source_user=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.surface_render_method='BLENDED';m.use_backface_culling=False
    m.use_backface_culling_shadow=False;m.use_transparency_overlap=False
    nt=m.node_tree;nt.nodes.clear();tex=nt.nodes.new('ShaderNodeTexImage');tex.name='SOURCE — choose image or video';tex.label='Источник: выберите свою alpha-последовательность';tex.location=(-450,180);tex.width=290;tex.image=image;tex.extension='CLIP';tex.interpolation='Linear'
    if source_user:
        for key in ['frame_start','frame_duration','frame_offset','use_auto_refresh','use_cyclic']:setattr(tex.image_user,key,getattr(source_user,key))
    else:tex.image_user.use_auto_refresh=True
    node=nt.nodes.new('ShaderNodeGroup');node.name='SHADOW CONTROLS';node.label='Тень: маска, плотность и затухание';node.node_tree=g;node.location=(-60,180);node.width=300
    output=nt.nodes.new('ShaderNodeOutputMaterial');output.location=(350,180);nt.links.new(tex.outputs['Alpha'],node.inputs['Маска']);nt.links.new(node.outputs['Тень'],output.inputs['Surface'])
    m.diffuse_color=(.015,.015,.015,.52);return m
source_node=actor.active_material.node_tree.nodes['Native RGBA · 573 frames']
img=source_node.image.copy();img.name='FH ITEM2 | Shadow alpha sequence';img.alpha_mode='STRAIGHT'
mat=material('FH ITEM2 | Controllable shadow',img,source_node.image_user)
template=material('PERSONA | Shadow template');template.use_fake_user=True;template.asset_mark();template.asset_data.description='Assign an independent material copy and choose your own alpha image/video in SOURCE. Disable object Shadow. The shared PERSONA | Shadow group is source-independent.'
shadow.data.materials.clear();shadow.data.materials.append(mat)

# Retain the author's chosen length/direction, but align the foot width to the
# original card. A sheared ground quad makes the silhouette start at the real feet.
dv=[shadow.matrix_world@v.co for v in shadow.data.vertices];direction=dv[3]-dv[0];direction.z=0;direction.normalize()
length=(dv[3]-dv[0]).length
av=[actor.matrix_world@v.co for v in actor.data.vertices];right=av[1]-av[0];right.z=0;width=right.length;right.normalize()
angle=math.atan2(right.y,right.x);rot=Matrix.Rotation(angle,4,'Z');local_direction=rot.to_3x3().inverted()@direction
base=shadow.data.shape_keys.key_blocks['Basis'];oldbase=[p.co.copy() for p in base.data];oldright=(oldbase[1]-oldbase[0]).normalized();oldup=(oldbase[3]-oldbase[0]).normalized();oldw=(oldbase[1]-oldbase[0]).length;oldh=(oldbase[3]-oldbase[0]).length
actor_key=actor.data.shape_keys.key_blocks['Ground contact — automatic source alignment'];height=av[3].z-av[0].z
rows=json.loads((ROOT/'Artifacts/Item2Grounding/sole_baselines.json').read_text());row=next(x for x in rows if x['frame']==s.frame_current)
foot_v=row['bottom_v'];base_offset=foot_v*length+actor_key.value*length/height
for key in shadow.data.shape_keys.key_blocks:
    for p in key.data:
        rel=p.co-oldbase[0];u=rel.dot(oldright)/oldw;v=rel.dot(oldup)/oldh
        p.co=Vector(((u-.5)*width,0,0))+local_direction*(v*length-base_offset)
for v,p in zip(shadow.data.vertices,base.data):v.co=p.co
shadow.data.update();shadow.location=((av[0].x+av[1].x)/2,(av[0].y+av[1].y)/2,.015);shadow.rotation_euler=(0,0,angle);shadow.scale=(1,1,1)
shadow.name='FH ITEM2 | Shadow — editable silhouette';shadow.data.name='FH ITEM2 | Editable ground shadow mesh'
shadow['usage']='G/R/S independently. Follows actor X/Y and Z rotation. Its artistic direction does not automatically follow lights. SOURCE image is independent; shader group is reusable.'
shadow['source_object']=actor.name;shadow['surface_clearance_m']=.015
shadow.visible_shadow=False;shadow.visible_glossy=False;shadow.visible_diffuse=False;shadow.hide_render=False;shadow.hide_viewport=False
actor.visible_shadow=False
old=bpy.data.objects['FH ITEM2 | Soft silhouette contact on wall'];old.hide_render=True;old.hide_viewport=True

bpy.context.view_layer.update();placed=shadow.matrix_world.copy()
c=shadow.constraints.new('CHILD_OF');c.name='Follow source X Y + heading';c.target=actor
c.use_location_x=True;c.use_location_y=True;c.use_location_z=False
c.use_rotation_x=False;c.use_rotation_y=False;c.use_rotation_z=True
c.use_scale_x=False;c.use_scale_y=False;c.use_scale_z=False
with bpy.context.temp_override(object=shadow,active_object=shadow):bpy.ops.constraint.childof_set_inverse(constraint=c.name,owner='OBJECT')
bpy.context.view_layer.update()
error=max(abs(shadow.matrix_world[i][j]-placed[i][j]) for i in range(4) for j in range(4));assert error<1e-4,error
assert geometry_snapshot([actor])==before['source']
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==before['architecture']
for o in bpy.context.selected_objects:o.select_set(False)
shadow.select_set(True);bpy.context.view_layer.objects.active=shadow
s.render.filepath='//../Artifacts/ControllableShadow/persona_editable_shadow.png'
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
print('EDITABLE_SHADOW_CREATED',json.dumps({'object':shadow.name,'material':mat.name,'length':length,'constraint_preserve_error':error}),flush=True)
bpy.ops.render.render(write_still=True)
