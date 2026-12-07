import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master
require_master()
"""Export master-authored heist locations, source markers and the metric car kit."""
import bpy,bmesh,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'SourceArt/Heists';OUT.mkdir(parents=True,exist_ok=True)
D={'source_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'materials':{},'meshes':{},'maps':{},'vehicle':{}}
vehicle_only = '--vehicle-only' in sys.argv
def en(l):
    l.exclude=False
    for c in l.children:en(c)
def at(p):return [p.x*100,-p.y*100,p.z*100]
def export(name,objects,origin=Vector(),skeletal=False):
    vs=[];fs=[];slots=[];uvs=[];mats=[];dep=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        if o.type not in {'MESH','FONT','CURVE'} or o.hide_render or o.get('source_only'):continue
        ev=o.evaluated_get(dep);me=ev.to_mesh();T=Matrix.Scale(100,4)@Matrix.Translation(-origin)@ev.matrix_world;start=len(vs);vs.extend(list(T@v.co) for v in me.vertices);local=[]
        for m in me.materials:
            if m not in mats:mats.append(m)
            local.append(mats.index(m))
            if m and m.name not in D['materials']:
                node=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None
                D['materials'][m.name]={'color':list(node.inputs['Base Color'].default_value if node else m.diffuse_color),'emission':float(node.inputs['Emission Strength'].default_value) if node else 0}
                if m.name.startswith('Sedan_'):
                    D['materials'][m.name].update(roughness=node.inputs['Roughness'].default_value,
                        metal=node.inputs['Metallic'].default_value, opacity=node.inputs['Alpha'].default_value)
        for p in me.polygons:
            fs.append([start+i for i in p.vertices]);slots.append(local[p.material_index] if local else 0)
            uvs.append([list(me.uv_layers.active.data[i].uv) for i in p.loop_indices] if me.uv_layers.active else [[vs[start+me.loops[i].vertex_index][0]*.01,vs[start+me.loops[i].vertex_index][1]*.01] for i in p.loop_indices])
        ev.to_mesh_clear()
    if not vs:return
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs)
    for m in mats:me.materials.append(m)
    uv=me.uv_layers.new(name='UVMap')
    for p,slot,coords in zip(me.polygons,slots,uvs):
        p.material_index=slot
        for i,co in zip(p.loop_indices,coords):uv.data[i].uv=co
    obj=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(obj);bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    rig=None
    if skeletal:
        arm=bpy.data.armatures.new('Export car skeleton');rig=bpy.data.objects.new('Export car skeleton',arm);bpy.context.scene.collection.objects.link(rig);obj.select_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
        src=bpy.data.objects['HeistCar Rig']
        for source in src.data.bones:
            bone=arm.edit_bones.new(source.name);bone.head=source.head_local*100;bone.tail=source.tail_local*100
            if source.parent:bone.parent=arm.edit_bones[source.parent.name]
        bpy.ops.object.mode_set(mode='OBJECT');obj.select_set(True);group=obj.vertex_groups.new(name='Root');group.add(list(range(len(me.vertices))),1,'REPLACE');mod=obj.modifiers.new('Car skeleton','ARMATURE');mod.object=rig
    bpy.context.scene.unit_settings.system='METRIC';bpy.context.scene.unit_settings.scale_length=.01
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),use_selection=True,object_types={'MESH','ARMATURE'} if skeletal else {'MESH'},add_leaf_bones=False,bake_anim=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')
    D['meshes'][name]={'materials':[m.name for m in mats],'skeletal':skeletal};bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(me)
    if rig:bpy.data.objects.remove(rig,do_unlink=True)
for sn,key in ([] if vehicle_only else [('05 | Bank','Bank'),('06 | Train Heist','TrainHeist')]):
    s=bpy.data.scenes['00 | PERSONA'];bpy.context.window.scene=s;en(bpy.context.view_layer.layer_collection);s.frame_set(1 if key=='Bank' else 5401);bpy.context.view_layer.update();root=bpy.data.collections['LOCATION | '+sn.replace(' | ',' ',1)];obs=list(root.all_objects);used=set();records=[];markers=[]
    trainroot=bpy.data.objects.get('Train moving root') if key=='TrainHeist' else None
    for o in obs:
        if not o.get('heist_role'):continue
        role=o['heist_role'];record={'role':role,'index':int(o.get('heist_index',0)),'position':at(o.matrix_world.translation),'yaw':-math.degrees(o.matrix_world.to_euler().z)}
        if role=='TrainRoot':continue
        children=list(o.children_recursive);used.update(children)
        if role=='TrainBox':
            if 'SM_TrainBox' not in D['meshes']:
                export('SM_TrainBox',[c for c in children if c.type=='MESH' and not c.get('crate_lid')],o.matrix_world.translation)
                lid=next(c for c in children if c.get('crate_lid'));export('SM_TrainBox_Lid',[lid],o.matrix_world@Vector((-.67,0,.71)))
            record['mesh']='SM_TrainBox';record['lid']='SM_TrainBox_Lid';record['train_local']=at(o.matrix_world.translation-trainroot.matrix_world.translation)
        elif children:
            mesh='SM_'+key+'_'+role+'_'+str(record['index']);export(mesh,children,o.matrix_world.translation);record['mesh']=mesh
        records.append(record)
    if trainroot:
        export('SM_HeistTrain',[o for o in trainroot.children_recursive if o not in used and o.type=='MESH'],trainroot.matrix_world.translation)
        records.append({'role':'TrainRoot','index':0,'position':at(trainroot.matrix_world.translation),'mesh':'SM_HeistTrain'})
        used.update(trainroot.children_recursive)
    meshes=[]
    for index,c in enumerate(root.children):
        group=[o for o in c.all_objects if o not in used and o.type in {'MESH','FONT','CURVE'} and not o.get('source_only')]
        name='SM_'+key+'_Environment_'+str(index);export(name,group)
        if name in D['meshes']:meshes.append(name)
    D['maps'][key]={'meshes':meshes,'markers':records,'lights':[{'position':at(o.matrix_world.translation),'energy':o.data.energy,'radius':o.get('unreal_radius',3000),'moving':bool(o.parent and o.parent.get('heist_role')=='TrainRoot')} for o in obs if o.type=='LIGHT']}
bpy.context.window.scene=bpy.data.scenes['00 | PERSONA']
cars=bpy.data.collections['VEHICLE | Heist sedan']
transport=bpy.context.view_layer.layer_collection.children['PERSONA | PROJECT'].children['03 | Транспорт']
transport.exclude=False
en(transport.children[cars.name])
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
body=[o for o in cars.all_objects if o.get('vehicle_part')=='Body'];export('SK_Sedan',body,skeletal=True)
parts=[]
for o in list(cars.all_objects):
    part=o.get('vehicle_part')
    if part and part!='Body':
        name='SM_Sedan_'+part;export(name,[o],o.matrix_world.translation);parts.append({'name':part,'mesh':name,'position':at(o.matrix_world.translation)})
D['vehicle']={'body':'SK_Sedan','source_sha256':D['source_sha256'],'parts':parts,'markers':{o['vehicle_marker']:at(o.matrix_world.translation) for o in cars.all_objects if o.get('vehicle_marker')}}
# The occupant library can be excluded in the default Fashion view layer.
def export_pose(kind):
    s=bpy.context.scene
    src=bpy.data.objects['Heist Occupant Rig'].copy()
    s.collection.objects.link(src)
    src.animation_data.action=bpy.data.actions['Heist '+kind];s.frame_set(1);bpy.context.view_layer.update()
    arm=src.data.copy();rig=bpy.data.objects.new('SK_Persona_Rig',arm);s.collection.objects.link(rig);bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
    for bone in arm.edit_bones:bone.head*=100;bone.tail*=100
    bpy.ops.object.mode_set(mode='OBJECT')
    for frame in [1,31]:
        s.frame_set(frame);bpy.context.view_layer.update()
        for bone in src.pose.bones:
            m=bone.matrix_basis.copy();m.translation*=100;rig.pose.bones[bone.name].matrix_basis=m
            p=rig.pose.bones[bone.name];p.rotation_mode='QUATERNION'
            for channel in ['location','rotation_quaternion','scale']:p.keyframe_insert(channel,frame=frame)
    s.unit_settings.scale_length=.01;s.render.fps=30;s.render.fps_base=1;s.frame_start=1;s.frame_end=31
    bpy.ops.export_scene.fbx(filepath=str(OUT/('A_'+kind+'.fbx')),use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,axis_forward='-Y',axis_up='Z',armature_nodetype='NULL',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS')
    bpy.data.objects.remove(rig,do_unlink=True)
    bpy.data.objects.remove(src,do_unlink=True)

export_pose('SedanPassenger')
if vehicle_only:
    manifest=OUT/'manifest.json'
    previous=json.loads(manifest.read_text(encoding='utf-8'))
    old=previous['vehicle']
    for name in [old.get('body','SK_HeistCar'),*[p['mesh'] for p in old['parts']]]:
        previous['meshes'].pop(name,None)
    previous['materials'].update(D['materials'])
    previous['meshes'].update(D['meshes'])
    previous['vehicle']=D['vehicle']
    manifest.write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PERSONA_SEDAN_EXPORT_OK',len(parts))
    sys.exit(0)
kit=bpy.data.collections['HEIST | Items']
# Excluded collections keep unevaluated transform caches. Export the item in
# its own active dependency graph rather than reading it from the car scene.
item_scene=bpy.data.scenes['00 | PERSONA'];bpy.context.window.scene=item_scene;en(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
points=[o.matrix_world@Vector(p) for o in kit.objects if o.type=='MESH' for p in o.bound_box]
size=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
assert all(abs(a-b)<.001 for a,b in zip(size,[.23,.15,.07])),size
export('SM_Dynamite',list(kit.objects))
for kind in ['Seated','Driving']:
    export_pose(kind)
ambient=bpy.data.images['Heist neutral ambient']
# Packed Images retain their original EXR bytes when saved directly. Encode the
# authored linear pixels through a generated image so the HDR is real Radiance.
encoded=bpy.data.images.new('Export neutral ambient',width=ambient.size[0],height=ambient.size[1],float_buffer=True)
encoded.colorspace_settings.name=ambient.colorspace_settings.name;encoded.pixels[:]=ambient.pixels[:]
encoded.filepath_raw=str(OUT/'T_HeistAmbient.hdr');encoded.file_format='HDR';encoded.save();bpy.data.images.remove(encoded)
assert (OUT/'T_HeistAmbient.hdr').read_bytes().startswith((b'#?RADIANCE',b'#?RGBE'))
(OUT/'manifest.json').write_text(json.dumps(D,ensure_ascii=False,indent=2),encoding='utf-8');print('PERSONA_HEIST_EXPORT_OK')
