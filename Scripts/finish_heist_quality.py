"""Finish the audited functional defects with batch geometry operations."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,math,runpy
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
def scene(name):
    bpy.context.window.scene=bpy.data.scenes[name]
    def en(l):
        l.exclude=False
        for c in l.children:en(c)
    en(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
def box(name,at,size,c,mat):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat);o=bpy.data.objects.new(name,me);c.objects.link(o);o.location=at;o.scale=size;return o
def union(objects,name):
    if len(objects)<2:return
    base=objects[0]
    for o in objects[1:]:m=base.modifiers.new('Structural union','BOOLEAN');m.operation='UNION';m.solver='EXACT';m.object=o
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(base.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
    if not me.polygons:raise RuntimeError('Empty structural union '+name)
    base.modifiers.clear();base.data=me;base.name=name
    for o in objects[1:]:bpy.data.objects.remove(o,do_unlink=True)
stone=bpy.data.materials['M_Heist_Stone'];dark=bpy.data.materials['M_Heist_Graphite'];steel=bpy.data.materials['M_Heist_Steel'];lamp=bpy.data.materials.get('M_Heist_Lamp') or bpy.data.materials.new('M_Heist_Lamp')
lamp.use_nodes=True;lamp.diffuse_color=(.8,.8,.8,1);p=lamp.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=lamp.diffuse_color;p.inputs['Emission Color'].default_value=lamp.diffuse_color;p.inputs['Emission Strength'].default_value=2
scene('05 | Bank');bank=bpy.data.collections['LOCATION | 05 Bank']
if not bank.get('quality_revision'):
    arch=bpy.data.collections['B05 | Bank architecture'];props=bpy.data.collections['B05 | Furniture and objectives']
    for o in arch.objects:
        if o.name.startswith('Bank entry pier'):o.location.z=1.55;o.scale.z=3.1
        if o.name=='Vault lintel':o.scale.y=2
        if o.name.startswith('Staff partition'):o.location.z=.1;o.scale.z=7.8
    # Guard the stair opening, leaving the upper approach and lower exit clear.
    for x in [138.75,141.25]:box('Stair safety parapet',(x,123.5,.55),(.12,9,1.1),arch,steel)
    for y in [128,130.5,133,135.5]:
        for x in [147.5,153.5]:box('Cash shelf support',(x,y,-3.56),(.12,.65,.48),props,steel)
    for o in props.objects:
        if o.type=='LIGHT' and o.location.z<0:o.location.z=-.65
    ld=bpy.data.lights.new('Vault approach lighting','AREA');ld.energy=1000;ld.size=5;lo=bpy.data.objects.new('Vault approach lighting',ld);props.objects.link(lo);lo.location=(141,127,-.65)
    union([o for o in arch.objects if o.type=='MESH' and not o.parent and not o.get('source_only')],'Bank editable structural shell')
    bank['quality_revision']=1
scene('06 | Train Heist');train=bpy.data.collections['LOCATION | 06 Train Heist']
if not train.get('quality_revision'):
    rolling=bpy.data.collections['T06 | Locomotive and wagons'];root=bpy.data.objects['Train moving root'];bpy.context.scene.frame_set(5401)
    union([o for o in rolling.objects if o.type=='MESH' and o.parent==root],'Train editable rolling stock')
    train['quality_revision']=1
for sn in ['05 | Bank','06 | Train Heist','Library | Heist sedan']:
    s=bpy.data.scenes[sn]
    if not s.world:
        s.world=bpy.data.worlds.new(sn+' ambient');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.12,.12,.12,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
scene('Library | Heist sedan');cars=bpy.data.collections['VEHICLE | Heist sedan']
if not cars.get('quality_revision'):
    body=bpy.data.objects['HeistCar Body'];bm=bmesh.new();bm.from_mesh(body.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0003);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(body.data);bm.free()
    for o in cars.all_objects:
        part=o.get('vehicle_part','')
        if part.startswith('Door_'):
            o.location.y+=.018 if o.location.y>0 else -.018
            o['vehicle_part']=('Door_FL' if o.location.y>0 else 'Door_FR') if abs(o.location.x)>1 else ('Door_RL' if o.location.y>0 else 'Door_RR')
        if o.name.startswith('Seat ') and o.name.endswith('back'):o.scale.y=.52
    for name,at,size,mat in [('Hood',(1.65,0,.75),(1.05,1.6,.08),steel),('Grille',(2.18,0,.48),(.08,1.5,.42),dark),('HeadlightL',(2.23,.6,.64),(.06,.3,.14),lamp),('HeadlightR',(2.23,-.6,.64),(.06,.3,.14),lamp)]:
        o=box('Car '+name,at,size,cars,mat);o['vehicle_part']='Body';g=o.vertex_groups.new(name='Root');g.add(list(range(len(o.data.vertices))),1,'REPLACE');m=o.modifiers.new('Vehicle skeleton','ARMATURE');m.object=bpy.data.objects['HeistCar Rig']
    bpy.data.objects['Driver camera'].location=(.45,.4,1.18)
    cars['quality_revision']=1
# No parked preview changes can alter rig transforms or user preferences.
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('PERSONA_HEIST_QUALITY_FIXED')
