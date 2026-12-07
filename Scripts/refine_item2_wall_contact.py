
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Integration';s=bpy.context.scene;s.frame_set(223);bpy.context.view_layer.update()
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];mat=actor.active_material;mat.node_tree.nodes['Fabric contrast — keep deep folds'].inputs['Gamma'].default_value=1.3
mat.node_tree.nodes['Body normal width'].inputs[1].default_value=2.5
bpy.data.lights['FH ITEM2 | Soft return from city openings'].energy=250
col=bpy.data.collections['FH | ITEM2 filmed character'];name='FH ITEM2 | Soft silhouette contact on wall'
assert bpy.data.objects.get(name) is None
# A camera-projected animated shadow is a deliberate 2.5D compositing aid, supported
# by the actual facade. It never covers the open city or changes the source cutout.
mesh=bpy.data.meshes.new(name+' mesh');mesh.from_pydata([(.62,5.98,.02),(9,5.98,.02),(9,5.98,10),(.62,5.98,10)],[],[(0,1,2,3)]);mesh.update()
shadow=bpy.data.objects.new(name,mesh);col.objects.link(shadow);shadow['purpose']='Soft animated 2.5D wall contact; camera-projected alpha, limited to facade, 2 cm surface clearance.'
if hasattr(shadow,'visible_shadow'):shadow.visible_shadow=False
m=bpy.data.materials.new('FH ITEM2 | Soft wall contact');m.use_nodes=True;m.surface_render_method='DITHERED';nt=m.node_tree;n=nt.nodes;l=nt.links;n.clear()
geo=n.new('ShaderNodeNewGeometry');geo.name='Actual wall position';cam=s.camera.matrix_world.translation
verts=[actor.matrix_world@v.co for v in actor.data.vertices];origin=verts[0];right=(verts[1]-verts[0]).normalized();up=Vector((0,0,1));front=right.cross(up).normalized();width=(verts[1]-verts[0]).length;height=(verts[3]-verts[0]).length;distance=(origin-cam).dot(front)
def vn(name,op,a,b=None):
    q=n.new('ShaderNodeVectorMath');q.name=name;q.operation=op
    if hasattr(a,'node'):l.new(a,q.inputs[0])
    else:q.inputs[0].default_value=a
    if b is not None:
        index='Scale' if op=='SCALE' else 1
        if hasattr(b,'node'):l.new(b,q.inputs[index])
        else:q.inputs[index].default_value=b
    return q.outputs['Value'] if op=='DOT_PRODUCT' else q.outputs['Vector']
def mn(name,op,a,b):
    q=n.new('ShaderNodeMath');q.name=name;q.operation=op
    for i,v in enumerate([a,b]):
        if hasattr(v,'node'):l.new(v,q.inputs[i])
        else:q.inputs[i].default_value=v
    return q.outputs[0]
ray=vn('Camera ray to wall','SUBTRACT',geo.outputs['Position'],cam);dot=vn('Ray onto card normal','DOT_PRODUCT',ray,front);t=mn('Project onto filmed plane','DIVIDE',distance,dot)
point=vn('Ray intersection','ADD',vn('Ray distance','SCALE',ray,t),cam);relative=vn('Filmed card origin','SUBTRACT',point,origin)
u=mn('Projected U','DIVIDE',vn('Horizontal','DOT_PRODUCT',relative,right),width);v=mn('Projected V','DIVIDE',vn('Vertical','DOT_PRODUCT',relative,up),height)
uv=n.new('ShaderNodeCombineXYZ');l.new(u,uv.inputs['X']);l.new(v,uv.inputs['Y'])
src=mat.node_tree.nodes['Native RGBA · 573 frames'];samples=[]
for idx,(du,dv,weight) in enumerate([(0,0,.2),(-.012,0,.1),(.012,0,.1),(0,-.012,.1),(0,.012,.1),(-.009,-.009,.1),(.009,-.009,.1),(-.009,.009,.1),(.009,.009,.1)]):
    shifted=vn('Soft projection offset '+str(idx),'ADD',uv.outputs[0],(du-.026,dv+.004,0))
    tex=n.new('ShaderNodeTexImage');tex.name='Animated shadow sample '+str(idx);tex.image=src.image;tex.extension='CLIP';l.new(shifted,tex.inputs['Vector'])
    for key in ['frame_start','frame_duration','frame_offset','use_auto_refresh','use_cyclic']:setattr(tex.image_user,key,getattr(src.image_user,key))
    samples.append(mn('Shadow weight '+str(idx),'MULTIPLY',tex.outputs['Alpha'],weight))
total=samples[0]
for i,x in enumerate(samples[1:]):total=mn('Soft average '+str(i),'ADD',total,x)
total=mn('Contact strength','MULTIPLY',total,.34)
bs=n.new('ShaderNodeBsdfPrincipled');bs.name='Wall occlusion';bs.inputs['Base Color'].default_value=(.002,.003,.004,1);bs.inputs['Roughness'].default_value=1;bs.inputs['Specular IOR Level'].default_value=0;l.new(total,bs.inputs['Alpha'])
output=n.new('ShaderNodeOutputMaterial');l.new(bs.outputs['BSDF'],output.inputs['Surface']);mesh.materials.append(m)

# Lay out both editable graphs by dependency depth, with separate rows for branches.
def arrange(tree):
    depth={}
    def level(node,visited=None):
        if node.name in depth:return depth[node.name]
        visited=set() if visited is None else visited
        if node.name in visited:return 0
        visited=visited|{node.name};parents=[lk.from_node for inp in node.inputs for lk in inp.links]
        depth[node.name]=max((level(p,visited)+1 for p in parents),default=0);return depth[node.name]
    rows={}
    for node in tree.nodes:
        d=level(node);r=rows.get(d,0);node.location=(d*260,-r*270);rows[d]=r+1
for tree in [mat.node_tree,m.node_tree,bpy.data.node_groups['CITY3 | Fog — artist controls']]:arrange(tree)
for node in mat.node_tree.nodes:
    if node.type=='OUTPUT_MATERIAL':node.label='Integrated character in the shared fog'
doc=(ROOT/'Docs/FASHION_FOG_CONTROLS.md').read_text(encoding='utf-8')
text=bpy.data.texts.get('READ ME | City fog and filmed character') or bpy.data.texts.new('READ ME | City fog and filmed character');text.clear();text.write(doc);text.use_module=False
s.frame_set(223);s.render.filepath='//../Artifacts/Item2Integration/persona_item2_integrated.png'
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER));bpy.ops.render.render(write_still=True)
print('WALL_CONTACT_REFINED',flush=True)
