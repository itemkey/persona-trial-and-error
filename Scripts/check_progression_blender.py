"""Targeted final source fixes and a compact source-quality report."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,json,runpy,math
from mathutils import Matrix,Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name,color,opacity in [('M_BuildPreview',(.65,.85,.85,1),.22),('M_BuildInvalid',(.7,.12,.08,1),.3)]:
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes=True;mat.use_fake_user=True;mat.diffuse_color=(*color[:3],opacity)
    node=mat.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=color;node.inputs['Alpha'].default_value=opacity;node.inputs['Roughness'].default_value=1
    mat['unreal_package']='/Game/Persona/Progression/'+name;mat['unreal_opacity']=opacity
bpy.context.window.scene=bpy.data.scenes['03 | Casino']
def enable(l):
    l.exclude=False
    for c in l.children:enable(c)
enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
cutter=bpy.data.objects['D09 · Lift aperture source'];shell=bpy.data.objects['D09 · Gaming hall / shell']
if not any(m.type=='BOOLEAN' and m.object==cutter for m in shell.modifiers):
    mod=shell.modifiers.new('Lift well through structural floor','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
for o in bpy.data.objects:
    if o.name.startswith('D09 · Well '):
        o.location.z=-1.23
        if abs(o.location.x)>3:o.scale.y=6.12
# Put gates across the lower landings, rather than beneath the upper landing.
root=bpy.data.collections['LOCATION | 02 Construction']
screens=bpy.data.collections.get('C17 | Stair security screens')
if not screens:screens=bpy.data.collections.new('C17 | Stair security screens');root.children.link(screens)
steel=bpy.data.objects['H01 · HUB lift walking surface'].data.materials[0]
sample_name='Casino | Dealer shotgun draw'
if not bpy.data.objects.get(sample_name):
    gun=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Library · SM_Shotgun_Body'))
    samples=bpy.data.collections.new('D09 | Dealer animation samples');bpy.data.collections['LOCATION | 03 Casino'].children.link(samples)
    sample=bpy.data.objects.new(sample_name,gun.data);samples.objects.link(sample);sample.scale=gun.scale.copy();sample.hide_render=True
    sample.rotation_euler.z=-math.pi/2
    sample.location=(-.12,2.5,.8);sample.keyframe_insert(data_path='location',frame=1)
    sample.location.z=1.35;sample.keyframe_insert(data_path='location',frame=25)
    sample.keyframe_insert(data_path='location',frame=76)
    sample['purpose']='Editable source sample for the casino dealer draw; existing shotgun mesh, 0.8 s raise, shot at 1 s.'
    sample['draw_duration']=.8;sample['draw_drop']=.55;sample['shot_time']=1.
    sample.animation_data.action.name='PERSONA | Casino dealer shotgun draw'
sample=bpy.data.objects[sample_name]
bpy.data.scenes['03 | Casino'].render.fps=30
bpy.data.scenes['03 | Casino'].render.fps_base=1
for layer in sample.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for curve in bag.fcurves:
                for point in curve.keyframe_points:point.interpolation='LINEAR'
for floor in range(3):
    gate=bpy.data.objects['Progression gate '+str(floor)];gate.location.x=-7.7;gate.location.y=-7.99 if floor%2==0 else 7.99
    name='C17 · Stair anti-bypass screen '+str(floor)
    old=bpy.data.objects.get(name)
    if old and old.get('screen_revision')==2:continue
    if old:
        mesh=old.data;bpy.data.objects.remove(old,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    bm=bmesh.new();yc=gate.location.y
    def solid(center,size):
        vs=bmesh.ops.create_cube(bm,size=1)['verts'];bmesh.ops.transform(bm,matrix=Matrix.Translation(center)@Matrix.Diagonal(Vector((*size,1))),verts=vs)
    def height(x):return floor*3.6+max(0,min(3.6,(x+7.5)*.5))
    for side in [-1,1]:
        y=yc+side*1.2
        for i in range(33):
            x=-8.8+i*10.85/32;solid((x,y,height(x)+1.4),(.055,.055,2.8))
        for i in range(32):
            x=-8.8+(i+.5)*10.85/32;solid((x,y,height(x)+2.77),(10.85/32,.075,.07))
    mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free();mesh.materials.append(steel);o=bpy.data.objects.new(name,mesh);screens.objects.link(o);o['screen_revision']=2
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();report=ns['check']()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print(json.dumps(report,ensure_ascii=False))
