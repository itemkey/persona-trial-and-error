"""Export the already saved canonical, clean occupant skin on PERSONA's bind rig."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master
import bpy,bmesh
from mathutils import Matrix
require_master();s=bpy.context.scene
OUT=Path(__file__).resolve().parents[1]/'SourceArt/Skin013';OUT.mkdir(parents=True,exist_ok=True)
def activate(l,inside=False):
    own=l.name in {'HEIST | Occupant poses','11 | Техническое'};sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
src=bpy.data.objects['Heist Occupant Rig'];src.data.pose_position='REST';s.frame_set(1);bpy.context.view_layer.update()
temp=bpy.data.collections.new('Skin export temporary');bpy.data.collections['11 | Техническое'].children.link(temp)
rig=bpy.data.objects.new('SK_Persona_Rig',src.data.copy());temp.objects.link(rig);rig.animation_data_clear();rig.data.pose_position='REST'
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for b in rig.data.edit_bones:b.head*=100;b.tail*=100
bpy.ops.object.mode_set(mode='OBJECT')
meshes=[];stats=[]
for old in src.children:
    if old.type!='MESH':continue
    o=old.copy();o.data=old.data.copy();temp.objects.link(o);o.name='SK_Persona_'+('Head' if 'Head' in old.name else 'Body');o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o.data.transform(Matrix.Scale(100,4),shape_keys=True)
    if o.data.shape_keys:
        o.data.shape_keys.animation_data_clear()
        for key in o.data.shape_keys.key_blocks:key.value=0
    for mod in o.modifiers:
        if mod.type=='ARMATURE':mod.object=rig
    unknown=[];zero=[]
    for v in o.data.vertices:
        names=[(o.vertex_groups[g.group].name,g.weight) for g in v.groups if g.weight>1e-6]
        if any(n not in rig.data.bones for n,w in names):unknown.append(v.index)
        if sum(w for n,w in names)<1e-5:zero.append(v.index)
    assert not unknown and not zero,(o.name,unknown[:10],zero[:10])
    stats.append({'mesh':o.name,'vertices':len(o.data.vertices),'unknown_weight_vertices':len(unknown),'unweighted_vertices':len(zero)})
    meshes.append(o)
def export(name,selected):
    bpy.ops.object.select_all(action='DESELECT')
    for o in selected:o.select_set(True)
    bpy.context.view_layer.objects.active=rig;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),use_selection=True,object_types={'MESH','ARMATURE'},add_leaf_bones=False,bake_anim=False,axis_forward='-Y',axis_up='Z',armature_nodetype='NULL',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')
export('SK_Persona',[rig]+meshes)
body=next(o for o in meshes if 'Body' in o.name);arms=body.copy();arms.data=body.data.copy();arms.name='SK_Persona_Arms';temp.objects.link(arms)
groups={g.index for g in arms.vertex_groups if g.name.startswith(('clavicle_','upperarm_','lowerarm_','hand_'))};keep={v.index for v in arms.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>=.5}
bm=bmesh.new();bm.from_mesh(arms.data);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS');bm.to_mesh(arms.data);bm.free()
export('SK_Persona_Arms',[rig,arms]);(OUT/'checks.json').write_text(json.dumps(stats,indent=2),encoding='utf-8');print('PERSONA_CLEAN_SKIN_EXPORT_OK')
