"""Author the progression kit in the master, without touching editor preferences."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy, bmesh
from mathutils import Vector, Matrix
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MASTER=PERSONA_MASTER
assert Path(bpy.data.filepath).resolve()==MASTER.resolve()
def scene(name):
    bpy.context.window.scene=bpy.data.scenes[name]
    def enable(l):
        l.exclude=False
        for c in l.children:enable(c)
    enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
def coll(name,parent):
    c=bpy.data.collections.get(name)
    if not c:c=bpy.data.collections.new(name);parent.children.link(c)
    return c
def box(name,loc,size,c,mat):
    o=bpy.data.objects.get(name)
    if o:return o
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    mesh=bpy.data.meshes.new(name);bm.to_mesh(mesh);bm.free()
    o=bpy.data.objects.new(name,mesh);c.objects.link(o);o.location=loc;o.scale=size
    if mat:mesh.materials.append(mat)
    return o
scene('01 | HUB')
steel=bpy.data.objects['H01 · HUB lift walking surface'].data.materials[0]
kit=coll('PROGRESSION | Workbench and money',bpy.data.collections['04 | Предметы и оружие'])
if not bpy.data.objects.get('Progression | Workbench vice'):
    scene('Archive | Phase 4 authoring')
    names=[['HUB_BenchVice'],['Workbench solid slab','Workbench backboard','Workbench tool rail'],['Workbench pedestal','Workbench lower shelf']]
    roots=[]
    for group in names:
        obs=[]
        for n in group:
            if n=='HUB_BenchVice':obs.extend([o for o in bpy.data.objects[n].children_recursive if o.type=='MESH'])
            else:obs.extend([o for o in bpy.data.objects if o.type=='MESH' and (o.name==n or o.name.startswith(n+'.')) and any(c.name=='HUB_Workbench' for c in o.users_collection)])
        roots.append(list(set(obs)))
    allobs=[o for g in roots for o in g]
    factor=180/7.298213005065918/100
    pts=[o.matrix_world@Vector(v)*factor for o in allobs for v in o.bound_box]
    origin=Vector(((min(v.x for v in pts)+max(v.x for v in pts))/2,(min(v.y for v in pts)+max(v.y for v in pts))/2,min(v.z for v in pts)))
    for index,(label,obs) in enumerate(zip(['vice','top','base'],roots)):
        parent=bpy.data.objects.new('Progression | Workbench '+label,None);kit.objects.link(parent)
        parent['assembly_part']=index+1
        for src in obs:
            ev=src.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=bpy.data.meshes.new_from_object(ev)
            mesh.transform(Matrix.Translation(-origin)@Matrix.Scale(factor,4)@src.matrix_world)
            ob=bpy.data.objects.new('WB '+label+' · '+src.name,mesh);kit.objects.link(ob);ob.parent=parent
            bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        parent['unreal_package']='/Game/Persona/Progression/Meshes/SM_WB_'+label
    money=box('Progression | Banknote',(4,0,.004),(.15,.075,.008),kit,steel)
    money['unreal_package']='/Game/Persona/Progression/Meshes/SM_Banknote'
scene('03 | Casino')
casino=bpy.data.collections['LOCATION | 03 Casino'];arrival=coll('D09 | Arrival lift',casino)
floor=bpy.data.objects['D09 · Floor / radial gaming enclosure']
if not bpy.data.objects.get('D09 · Lift aperture source'):
    cutter=box('D09 · Lift aperture source',(0,-6,-.3),(6.12,6.12,1.2),arrival,None)
    mod=floor.modifiers.new('Lift opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    cutter.hide_render=True;cutter.hide_set(True);cutter.display_type='WIRE'
    for src in bpy.data.collections['HUB.01 | Centre lift'].all_objects:
        if src.type!='MESH' or 'well' in src.name.lower() or 'threshold' in src.name.lower():continue
        ob=src.copy();ob.data=src.data;arrival.objects.link(ob);ob.name='D09 Arrival · '+src.name
        ob.parent=None;ob.matrix_world=src.matrix_world.copy();ob.location.y-=6
    for x,y,sx,sy in [(-3.12,-6,.12,6.24),(3.12,-6,.12,6.24),(0,-9.12,6.24,.12),(0,-2.88,6.24,.12)]:
        box('D09 · Well '+str((x,y)),(x,y,-1.2),(sx,sy,2.4),arrival,steel)
scene('02 | Construction')
gates=coll('C17 | Progression gates',bpy.data.collections['LOCATION | 02 Construction'])
for i in range(3):
    y=-7.85 if i%2==0 else 7.85
    # Full-height mesh gates span the single stair corridor, with clearance above.
    o=box('Progression gate '+str(i),(-7.7,y,i*3.6+1.55),(.14,2.32,3.1),gates,steel)
    o['gate_floor']=i
# Last floor's reward is kept in a physical lockable cage until its guards fall.
for j,(loc,size) in enumerate([((-4.72,2.68,12.1),(2.5,.12,2.6)),((-5.91,3.45,12.1),(.12,1.42,2.6)),((-3.53,3.45,12.1),(.12,1.42,2.6)),((-4.72,4.22,12.1),(2.5,.12,2.6)),((-4.72,3.45,13.46),(2.5,1.66,.12))]):
    o=box('Progression reward cage '+str(j),loc,size,gates,steel);o['gate_floor']=3
exec(compile((ROOT/'Scripts/organize_blender_hierarchy.py').read_text(encoding='utf-8'),'hierarchy','exec'),{'__name__':'progression_author','__file__':str(ROOT/'Scripts/organize_blender_hierarchy.py')})
# Use its standard hierarchy normalization, then save the only master.
import runpy
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']()
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
print('PERSONA_PROGRESSION_AUTHOR_OK')
