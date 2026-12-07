"""Restore the archived freestanding terminal; keep arrow controls on the lift."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,math,runpy
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).resolve()==(PERSONA_MASTER).resolve()
def scene(name):
    bpy.context.window.scene=bpy.data.scenes[name]
    def enable(layer):
        layer.exclude=False
        for child in layer.children:enable(child)
    enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
scene('01 | HUB')
collection=bpy.data.collections['HUB.04 | Trial terminal']
# Replace only this authored control kit, including the previous combined monitor.
for obj in list(collection.objects):
    data=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
    if data and data.users==0:
        if isinstance(data,bpy.types.Mesh):bpy.data.meshes.remove(data)
        elif isinstance(data,bpy.types.Curve):bpy.data.curves.remove(data)
white=bpy.data.materials['HUB terminal lettering'];button=bpy.data.materials['HUB terminal buttons']
font=bpy.data.fonts.load('C:/Windows/Fonts/arial.ttf',check_existing=True);font.pack()
terminal_origin=Vector((-4.45,4.0,0))
marker=bpy.data.objects.new('H01 · Trial terminal pivot',None);collection.objects.link(marker);marker.location=terminal_origin
marker['purpose']='Freestanding terminal, fixed to the hub floor outside the moving lift.'
scene('Archive | Phase 4 authoring')
source=bpy.data.objects['HUB_BasementTerminal'];factor=180/7.298213005065918/100
transform=Matrix.Translation(terminal_origin)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(factor,4)@source.matrix_world.to_quaternion().inverted().to_matrix().to_4x4()@Matrix.Translation(-source.matrix_world.translation)
deps=bpy.context.evaluated_depsgraph_get()
for src in source.children_recursive:
    if src.type!='MESH':continue
    mesh=bpy.data.meshes.new_from_object(src.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
    obj=bpy.data.objects.new('H01 · Standalone '+src.name,mesh);collection.objects.link(obj)
    obj.matrix_world=transform@src.matrix_world;obj['lift_control']='terminal';obj['source_object']=src.name
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
scene('01 | HUB')
for name,body,z,size in [('Title','ИСПЫТАНИЯ',1.6,.064)]:
    data=bpy.data.curves.new('Terminal '+name,'FONT');obj=bpy.data.objects.new('H01 · Standalone '+name,data);collection.objects.link(obj)
    data.body=body;data.font=font;data.align_x='CENTER';data.align_y='CENTER';data.size=size;data.materials.append(white)
    obj.location=terminal_origin+Vector((0,.33,z));obj.rotation_euler=(math.pi/2,0,math.pi);obj['lift_control']='terminal'
anchor=bpy.data.objects['H01 · HUB lift control foot'].matrix_world.translation.copy();anchor.z=0
face=bpy.data.objects['H01 · HUB lift control face'];face.dimensions=(.29,.22,.45);face.location.z=1.13
def cube(name,position,size,mat,kind):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj);obj.location=anchor+Vector(position);obj.scale=size;mesh.materials.append(mat);obj['lift_control']=kind
for kind,z,direction in [('return',1.23,1),('depart',1.04,-1)]:
    cube('H01 · Lift '+kind+' button',(0,.173,z),(.23,.035,.16),button,kind)
    outline=[(-.019,-.058),(.019,-.058),(.019,.003),(.062,.003),(0,.062),(-.062,.003),(-.019,.003)]
    vertices=[(x,y,h*direction) for y in [.188,.202] for x,h in outline];n=len(outline)
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new('Lift arrow '+kind);mesh.from_pydata(vertices,[],faces)
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new('H01 · Lift '+kind+' arrow',mesh);collection.objects.link(obj);obj.location=anchor+Vector((0,0,z));mesh.materials.append(white);obj['lift_control']=kind
for obj in collection.objects:
    kind=obj.get('lift_control')
    if kind:obj['unreal_package']='/Game/Persona/Progression/Meshes/SM_Hub_Control_'+kind
collection['purpose']='Archived freestanding terminal outside the lift; up/down arrow controls on a separate lift pedestal.'
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('PERSONA_HUB_TERMINAL_AUTHORED')
