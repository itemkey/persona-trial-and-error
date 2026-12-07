"""Local functional geometry fixes; preserve the archive and all existing rigs."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,math,runpy
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
scene=bpy.data.scenes['05 | Bank'];bpy.context.window.scene=scene
def en(l):
    l.exclude=False
    for c in l.children:en(c)
en(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
def box(name,at,size,c,mat):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat);o=bpy.data.objects.new(name,me);c.objects.link(o);o.location=at;o.scale=size;return o
bank=bpy.data.collections['LOCATION | 05 Bank'];arch=bpy.data.collections['B05 | Bank architecture'];ground=bpy.data.collections['B05 | District and road'];stone=bpy.data.materials['M_Heist_Stone'];steel=bpy.data.materials['M_Heist_Steel']
if not bank.get('excavated'):
    cutter=box('Bank excavation source',(142,130,-.2),(28,24,1.2),arch,stone);cutter.hide_render=True;cutter.hide_set(True);cutter.display_type='WIRE';cutter['source_only']=True
    for o in ground.objects:
        if o.name.startswith('Ground '):m=o.modifiers.new('Real basement excavation','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
    for o in arch.objects:
        if o.name.startswith('Vault wall'):
            if o.location.y<132:o.location.y=124.4;o.scale.y=13.2
            else:o.location.y=137.6;o.scale.y=9.2
    for y in [127.4,132.6]:box('Bank entry pier',(127.8,y,2.1),(.4,2,4.2),arch,stone)
    for y in [127.6,132.4]:box('Vestibule side',(129.5,y,1.5),(3,.12,3),arch,stone)
    bank['excavated']=True
# Union the overlapping road junctions in one batch per map.
for sn,cn in [('05 | Bank','B05 | District and road'),('06 | Train Heist','T06 | Railway district')]:
    bpy.context.window.scene=bpy.data.scenes[sn];en(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update();c=bpy.data.collections[cn]
    roads=[o for o in c.objects if o.name.startswith('Road ') and not o.name.startswith('Road verge')]
    if len(roads)>1:
        base=roads[0]
        for other in roads[1:]:m=base.modifiers.new('Road union','BOOLEAN');m.operation='UNION';m.solver='EXACT';m.object=other
        dep=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(base.evaluated_get(dep),preserve_all_data_layers=True,depsgraph=dep);base.modifiers.clear();base.data=me;base.name='Road continuous surface'
        for other in roads[1:]:bpy.data.objects.remove(other,do_unlink=True)
cars=bpy.data.collections['VEHICLE | Heist sedan'];bpy.context.window.scene=bpy.data.scenes['Library | Heist sedan'];en(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
if not cars.get('hinge_revision'):
    for o in cars.all_objects:
        part=o.get('vehicle_part')
        if part in ['Trunk','Gear','Handbrake','Clutch','Brake','Throttle']:
            at=o.matrix_world.translation.copy();pivot=at.copy()
            if part=='Trunk':pivot.x+=.45
            if part=='Gear':pivot.z-=.125
            if part in ['Clutch','Brake','Throttle']:pivot.x+=.075
            me=o.data.copy();me.transform(Matrix.Translation(-pivot)@o.matrix_world);o.data=me;o.matrix_world=Matrix.Translation(pivot)
    for o in cars.objects:
        if str(o.get('vehicle_part','')).startswith('Door_'):
            o.keyframe_insert(data_path='rotation_euler',frame=1);o.rotation_euler.z=.9 if o.location.y>0 else -.9;o.keyframe_insert(data_path='rotation_euler',frame=21);o.rotation_euler.z=0
    steering=next(o for o in cars.all_objects if o.get('vehicle_part')=='Steering');vs=[];fs=[]
    for i in range(24):
        a=2*math.pi*i/24
        for j in range(8):
            b=2*math.pi*j/8;r=.17+.018*math.cos(b);vs.append((.018*math.sin(b),r*math.cos(a),r*math.sin(a)))
    for i in range(24):
        for j in range(8):fs.append((i*8+j,((i+1)%24)*8+j,((i+1)%24)*8+(j+1)%8,i*8+(j+1)%8))
    me=bpy.data.meshes.new('Steering ring');me.from_pydata(vs,[],fs);me.materials.append(steel);steering.data=me;steering.scale=(1,1,1);cars['hinge_revision']=1
# Add rail wheels to the editable train kit, in its local stopped pose.
bpy.context.window.scene=bpy.data.scenes['06 | Train Heist'];en(bpy.context.view_layer.layer_collection);bpy.context.scene.frame_set(5401)
rolling=bpy.data.collections['T06 | Locomotive and wagons'];root=bpy.data.objects['Train moving root']
if not rolling.get('wheels_authored'):
    for x in [-4,0,4]+[(-14-w*13)+dx for w in range(5) for dx in [-5,-4,4,5]]:
        for y in [-.75,.75]:
            bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=16,radius1=.25,radius2=.25,depth=.13);me=bpy.data.meshes.new('Rail wheel');bm.to_mesh(me);bm.free();me.transform(Matrix.Rotation(math.pi/2,4,'X'));me.materials.append(steel)
            o=bpy.data.objects.new('Rail wheel',me);rolling.objects.link(o);o.parent=root;o.location=(x,y,.42)
    rolling['wheels_authored']=True
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('PERSONA_HEIST_SOURCES_REFINED')
