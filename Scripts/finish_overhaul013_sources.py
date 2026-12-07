"""Local corrections to saved gameplay sources; never rebuild the author city."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
import bpy,bmesh
from mathutils import Vector
require_master()
s=bpy.context.scene
if s.get('persona_overhaul013_finished'):raise SystemExit(0)
def collection(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
def box(name,at,size,parent,mat):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    for v in me.vertices:v.co*=Vector(size)
    me.materials.append(mat);o=bpy.data.objects.new(name,me);parent.objects.link(o);o.location=at;return o
def disk(name,at,normal,parent,mat):
    n=Vector(normal);t=n.cross(Vector((0,0,1))) if abs(n.z)<.5 else Vector((1,0,0));t.normalize();u=n.cross(t)
    centre=Vector(at);verts=[centre]+[centre+.0014*(t*math.cos(i*math.tau/12)+u*math.sin(i*math.tau/12)) for i in range(12)]
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(0,1+i,1+(i+1)%12) for i in range(12)]);me.materials.append(mat);o=bpy.data.objects.new(name,me);parent.objects.link(o)
white=bpy.data.materials['Casino013 | Paper and lettering'];black=bpy.data.materials['Casino013 | Charcoal'];steel=bpy.data.materials['Casino013 | Steel']
dice=bpy.data.collections['Casino physical dice']
for o in list(dice.objects):
    if o.name.startswith('Die pip'):bpy.data.objects.remove(o,do_unlink=True)
patterns={1:[(0,0)],2:[(-1,-1),(1,1)],3:[(-1,-1),(0,0),(1,1)],4:[(-1,-1),(-1,1),(1,-1),(1,1)],5:[(-1,-1),(-1,1),(0,0),(1,-1),(1,1)],6:[(-1,-1),(-1,0),(-1,1),(1,-1),(1,0),(1,1)]}
normals=[(0,0,1),(0,1,0),(-1,0,0),(1,0,0),(0,-1,0),(0,0,-1)]
for value,normal in enumerate(normals,1):
    n=Vector(normal);t=n.cross(Vector((0,0,1))) if abs(n.z)<.5 else Vector((1,0,0));t.normalize();u=n.cross(t)
    for i,(x,y) in enumerate(patterns[value]):disk('Die pip %d %d'%(value,i),Vector((0,0,.014))+n*.0143+t*x*.006+u*y*.006,n,dice,black)
lib=bpy.data.collections['CASINO | Gameplay resources 013']
# A mesh copy of the complete wheel retains editable labels and numbering.
wheel=collection('Casino animated wheel',lib);wheel['casino_resource']='Wheel';wheel['export_origin']=[-4.0,6.1,.825]
root=bpy.data.collections['LOCATION | 03 Casino']
for o in list(root.all_objects):
    if o.name.startswith('Casino013 editable wheel') or o.name.startswith('Roulette pocket'):
        clone=o.copy();clone.data=o.data.copy();wheel.objects.link(clone);clone.name='Resource '+o.name
        o['source_only']=True;o.hide_render=True
transit=collection('LIFT | Transit enclosure 013',lib);transit['casino_resource']='LiftTransit';transit['export_origin']=[0,0,0]
# Four walls plus a ceiling conceal distant maps during movement; invisible at rest.
for name,at,size in [('left',(-3.02,0,2.1),(.12,6.16,4.2)),('right',(3.02,0,2.1),(.12,6.16,4.2)),('front',(0,-3.02,2.1),(5.92,.12,4.2)),('rear',(0,3.02,2.1),(5.92,.12,4.2)),('ceiling',(0,0,4.24),(6.16,6.16,.12))]:box('Lift transit '+name,at,size,transit,steel)
s['persona_overhaul013_finished']=True
organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('OVERHAUL013_FINISH_SAVED')
