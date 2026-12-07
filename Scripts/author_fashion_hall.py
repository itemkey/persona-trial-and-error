"""Author the clothing set in the master. Run manually in background, autoexec off."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy
import math
import json
import hashlib
import struct
import shutil
import sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
MASTER = PERSONA_MASTER
OUT = ROOT / 'Artifacts/FashionHall'
sys.path.insert(0, str(ROOT / 'Scripts'))
import organize_blender_hierarchy as hierarchy


def curves(action):
    return [f for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for f in bag.fcurves]


def digest_mesh(mesh):
    h = hashlib.sha256()
    for v in mesh.vertices:
        h.update(struct.pack('3f', *v.co))
    for p in mesh.polygons:
        h.update(struct.pack(str(len(p.vertices)) + 'I', *p.vertices))
        h.update(struct.pack('I?', p.material_index, p.use_smooth))
    if mesh.shape_keys:
        for key in mesh.shape_keys.key_blocks:
            h.update(key.name.encode())
            for p in key.data:
                h.update(struct.pack('3f', *p.co))
    return h.hexdigest()


def original_snapshot(names=None):
    """Authored data only: evaluated matrices change when a scene is evaluated."""
    obs = [bpy.data.objects[n] for n in names] if names else list(bpy.data.objects)
    result = {}
    mesh_hashes = {}
    for o in obs:
        item = {'type': o.type, 'data': o.data.name if o.data else None,
                'location': list(o.location), 'scale': list(o.scale),
                'rotation': list(o.rotation_euler), 'quaternion': list(o.rotation_quaternion),
                'parent': o.parent.name if o.parent else None,
                'materials': [m.name if m else None for m in o.data.materials]
                if o.type == 'MESH' else [],
                'modifiers': [(m.name, m.type) for m in o.modifiers]}
        if o.type == 'MESH':
            if o.data.name not in mesh_hashes:
                mesh_hashes[o.data.name] = digest_mesh(o.data)
            item['mesh_hash'] = mesh_hashes[o.data.name]
        if o.type == 'ARMATURE':
            item['bones'] = [(b.name, list(b.head_local), list(b.tail_local),
                              b.parent.name if b.parent else None) for b in o.data.bones]
            item['pose'] = [(p.name, list(p.location), list(p.rotation_quaternion), list(p.scale),
                             [(c.name, c.type, getattr(getattr(c, 'target', None), 'name', None),
                               getattr(c, 'subtarget', None)) for c in p.constraints])
                            for p in o.pose.bones]
        result[o.name] = item
    # Round-trip tuples to the same JSON-compatible representation as the saved baseline.
    return json.loads(json.dumps(result))


def collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def remap_pointers(owner, mapping):
    for prop in owner.bl_rna.properties:
        if prop.type != 'POINTER' or prop.is_readonly or prop.identifier == 'rna_type':
            continue
        try:
            value = getattr(owner, prop.identifier)
            if isinstance(value, bpy.types.ID) and value in mapping:
                setattr(owner, prop.identifier, mapping[value])
        except (TypeError, AttributeError, RuntimeError):
            pass


def remap_drivers(data, mapping):
    ad = getattr(data, 'animation_data', None)
    if not ad:
        return
    if ad.action:
        ad.action = ad.action.copy()
    for f in ad.drivers:
        for v in f.driver.variables:
            for target in v.targets:
                if target.id in mapping:
                    target.id = mapping[target.id]


def copy_group(group, prefix, mapping):
    if group in mapping:
        return mapping[group]
    new = group.copy()
    new.name = prefix + ' | ' + group.name.split(' | ')[-1]
    mapping[group] = new
    for node in new.nodes:
        if node.type == 'GROUP' and node.node_tree:
            node.node_tree = copy_group(node.node_tree, prefix, mapping)
        remap_pointers(node, mapping)
    remap_drivers(new, mapping)
    return new


def clone_character(source, parent, prefix):
    """Independent datablocks; keep original rig, skinning, corrections and controllers."""
    source_objects = list(source.all_objects)
    dest = collection(prefix, parent)
    mapping = {source: dest}
    colmap = {source: dest}
    def clone_tree(src):
        for child in src.children:
            colmap[child] = collection(prefix + ' | ' + child.name, colmap[src])
            mapping[child] = colmap[child]
            clone_tree(child)
    clone_tree(source)
    for src in source_objects:
        dst = src.copy()
        suffix = ('Rig' if src.type == 'ARMATURE' else
                  'Body' if src.name == 'Body.007' or src.name.endswith(' | Body') else
                  'Head' if src.name == 'Head.007' or src.name.endswith(' | Head') else
                  'Control ' + src.name.split('Control ')[-1].removeprefix('P03_WGT_'))
        dst.name = prefix + ' | ' + suffix
        if src.data:
            dst.data = src.data.copy()
            dst.data.name = dst.name
            mapping[src.data] = dst.data
            if src.type == 'MESH' and src.data.shape_keys:
                mapping[src.data.shape_keys] = dst.data.shape_keys
        mapping[src] = dst
        for src_col in src.users_collection:
            if src_col in colmap:
                colmap[src_col].objects.link(dst)
        dst.hide_select = False
        dst.hide_viewport = False
        dst['asset_source'] = src.name
    for src in source_objects:
        dst = mapping[src]
        remap_pointers(dst, mapping)
        # Assigning a new parent resets parent inverse, including bone parenting.
        dst.matrix_parent_inverse = src.matrix_parent_inverse.copy()
        dst.matrix_basis = src.matrix_basis.copy()
        for mod in dst.modifiers:
            remap_pointers(mod, mapping)
            if mod.type == 'NODES' and mod.node_group:
                mod.node_group = copy_group(mod.node_group, prefix, mapping)
            try:
                keys = list(mod.keys())
            except TypeError:
                keys = []
            for key in keys:
                value = mod[key]
                if isinstance(value, bpy.types.ID) and value in mapping:
                    mod[key] = mapping[value]
        for c in dst.constraints:
            remap_pointers(c, mapping)
        if dst.type == 'ARMATURE':
            for p in dst.pose.bones:
                remap_pointers(p, mapping)
                for c in p.constraints:
                    remap_pointers(c, mapping)
        remap_drivers(dst, mapping)
        if dst.data:
            remap_drivers(dst.data, mapping)
        if dst.type == 'MESH':
            if dst.data.shape_keys:
                remap_drivers(dst.data.shape_keys, mapping)
            for i, mat in enumerate(dst.data.materials):
                if mat:
                    if mat not in mapping:
                        mapping[mat] = mat.copy()
                        mapping[mat].name = prefix + ' | Black'
                    dst.data.materials[i] = mapping[mat]
            if 'Control ' in dst.name:
                dst.hide_render = True
                if dst.name in bpy.context.view_layer.objects:
                    dst.hide_set(True)
    return dest, next(o for o in dest.all_objects if o.type == 'ARMATURE')


def material(name, color, roughness=1, bump=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Specular IOR Level'].default_value = .35 if roughness < .5 else .12
    if bump:
        n = m.node_tree.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = .42 if roughness < .5 else .7
        n.inputs['Detail'].default_value = 1.2
        tex = m.node_tree.nodes.new('ShaderNodeTexCoord')
        m.node_tree.links.new(tex.outputs['Object'], n.inputs['Vector'])
        b = m.node_tree.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = .3
        b.inputs['Distance'].default_value = bump
        m.node_tree.links.new(n.outputs['Fac'], b.inputs['Height'])
        m.node_tree.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def box(name, center, size, mat, col, bevel=0):
    sx, sy, sz = [v / 2 for v in size]
    vs = [(-sx,-sy,-sz), (sx,-sy,-sz), (sx,sy,-sz), (-sx,sy,-sz),
          (-sx,-sy,sz), (sx,-sy,sz), (sx,sy,sz), (-sx,sy,sz)]
    faces = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = center
    if mat:
        mesh.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new('Small architectural edge', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
    return obj


def empty(name, col, pos=(0,0,0)):
    obj = bpy.data.objects.new(name, None)
    col.objects.link(obj)
    obj.location = pos
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = .25
    return obj


def area(name, pos, target, power, sizex, sizey, col):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = power
    data.shape = 'RECTANGLE'
    data.size = sizex
    data.size_y = sizey
    data.color = (.86, .92, 1.0)
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


def pblocation(rig, name, delta):
    p = rig.pose.bones[name]
    p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector(delta)


def neutral_pose(rig):
    for p in rig.pose.bones:
        p.matrix_basis = Matrix.Identity(4)
    pblocation(rig, 'Bone.005', (0, 0, -.10))
    for side, sign in [('L',1), ('R',-1)]:
        hand = rig.pose.bones['Bone.014.'+side]
        desired = Vector((sign*1.03, -.03, 3.02))
        delta = desired - hand.bone.head_local
        pblocation(rig, hand.name, delta)
        pole = rig.pose.bones['Bone.013.'+side]
        pblocation(rig, pole.name, Vector((sign*1.7,.95,3.8))-pole.bone.head_local-delta)


def mesh_bounds(objects, deps):
    points = []
    for obj in objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        points.extend(ev.matrix_world @ v.co for v in mesh.vertices)
        ev.to_mesh_clear()
    return [min(v[i] for v in points) for i in range(3)], [max(v[i] for v in points) for i in range(3)]


def animate_angel(col, rig, idx, start, heading, speed, period, phase):
    name = 'FH Angel ' + chr(65+idx) + ' | Path'
    root = bpy.data.objects.get(name) or empty(name, col)
    old_actions=[]
    for o in [root,rig]:
        if o.animation_data:
            if o.animation_data.action:old_actions.append(o.animation_data.action)
            old_actions.extend(st.action for tr in o.animation_data.nla_tracks for st in tr.strips if st.action)
            o.animation_data_clear()
    for action in set(old_actions):
        if action.name.startswith('FH Angel '):bpy.data.actions.remove(action)
    root.location=(0,0,0);root.rotation_euler=(0,0,0);root.scale=(1,1,1)
    for o in list(col.all_objects):
        if o != root and o.parent is None:
            o.parent = root
    neutral_pose(rig)
    bpy.context.view_layer.update()
    lo, hi = mesh_bounds(col.all_objects, bpy.context.evaluated_depsgraph_get())
    factor = 1.8 / (hi[2]-lo[2])
    root.scale = (factor,)*3
    root.location.z = -lo[2]*factor + .006
    ground_z = root.location.z
    length = math.hypot(*heading)
    dx, dy = [v/length for v in heading]
    root.rotation_euler.z = math.atan2(dx, -dy)
    for frame in [1,601]:
        t=(frame-1)/30
        root.location = (start[0]+dx*speed*t, start[1]+dy*speed*t, ground_z)
        root.keyframe_insert('location', frame=frame)
    root.animation_data.action.name = root.name + ' travel'
    for f in curves(root.animation_data.action):
        for k in f.keyframe_points:
            k.interpolation = 'LINEAR'
    native = factor * rig.scale.y
    T=period/30
    stance=.62
    travel=speed*T/native
    amp=travel*stance/2
    # One full cycle, with velocity-continuous foot targets and a real planted phase.
    for frame in range(1,period+2):
        phase_t=(frame-1)/period
        hip_z=-.12 + .045*math.cos(4*math.pi*phase_t)
        pblocation(rig,'Bone.005',(.035*math.sin(2*math.pi*phase_t),0,hip_z))
        rig.pose.bones['Bone.005'].rotation_mode='XYZ'
        rig.pose.bones['Bone.005'].rotation_euler=(0,.018*math.sin(2*math.pi*phase_t),.025*math.sin(2*math.pi*phase_t))
        rig.pose.bones['Bone.007'].rotation_mode='XYZ'
        rig.pose.bones['Bone.007'].rotation_euler=(.015,0,-.025*math.sin(2*math.pi*phase_t))
        rig.pose.bones['Bone.011'].rotation_mode='XYZ'
        rig.pose.bones['Bone.011'].rotation_euler=(.008*math.cos(2*math.pi*phase_t),0,.012*math.sin(2*math.pi*phase_t))
        for side,sign,offset in [('L',1,0),('R',-1,.5)]:
            q=(phase_t+offset)%1
            if q < stance:
                y=-amp+travel*q
                z=0
            else:
                u=(q-stance)/(1-stance)
                h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u
                h01=-2*u**3+3*u*u; h11=u**3-u*u
                y=h00*amp+h01*(-amp)+(h10+h11)*travel*(1-stance)
                z=(.075/native)*math.sin(math.pi*u)**2
            pblocation(rig,'Bone.004.'+side,(0,y,z))
            # Knees continue to bend forward; the pole follows half the foot excursion.
            pblocation(rig,'Bone.003.'+side,(0,y*.45,0))
            hand=rig.pose.bones['Bone.014.'+side]
            sway=.32*math.cos(2*math.pi*(phase_t+offset))
            desired=Vector((sign*1.03,-.03+sway,3.02+.035*math.cos(4*math.pi*phase_t)))
            delta=desired-hand.bone.head_local
            pblocation(rig,hand.name,delta)
            pole=rig.pose.bones['Bone.013.'+side]
            pblocation(rig,pole.name,Vector((sign*1.7,.95+sway*.5,3.8))-pole.bone.head_local-delta)
        for name in ['Bone.005','Bone.007','Bone.011']:
            p=rig.pose.bones[name]
            p.keyframe_insert('location',frame=frame)
            p.keyframe_insert('rotation_euler',frame=frame)
        for side in ['L','R']:
            for stem in ['Bone.004.','Bone.003.','Bone.014.','Bone.013.']:
                rig.pose.bones[stem+side].keyframe_insert('location',frame=frame)
    action=rig.animation_data.action
    action.name='FH Angel '+chr(65+idx)+' | Walk cycle'
    action.use_fake_user=True
    for f in curves(action):
        for k in f.keyframe_points:
            k.interpolation='LINEAR'
    rig.animation_data.action=None
    track=rig.animation_data.nla_tracks.new()
    track.name='Editable walk loop'
    strip=track.strips.new(action.name,1-phase,action)
    strip.action_frame_start=1
    strip.action_frame_end=period+1
    strip.repeat=math.ceil((601+phase)/period)+1
    strip.blend_type='REPLACE'
    strip.extrapolation='NOTHING'
    root['speed_m_s']=speed
    root['cycle_frames']=period
    root['phase_frames']=phase
    root['stance_fraction']=stance
    root['native_scale']=native
    root['route_start']=list(start)
    root['route_direction']=[dx,dy]
    root['character_height_m']=1.8
    return root


def compositor(scene):
    g=bpy.data.node_groups.new('FH | DRAWN atmosphere','CompositorNodeTree')
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    scene.compositing_node_group=g
    n=g.nodes; link=g.links
    render=n.new('CompositorNodeRLayers');render.scene=scene;render.layer=scene.view_layers[0].name
    render.name='FH | Beauty, fog and reflections';render.location=(-800,200)
    mono=n.new('CompositorNodeHueSat');mono.inputs['Saturation'].default_value=.12;mono.location=(-600,250)
    link.new(render.outputs['Image'],mono.inputs['Image'])
    bw=n.new('CompositorNodeRGBToBW');link.new(mono.outputs['Image'],bw.inputs['Image'])
    mult=n.new('ShaderNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=9;link.new(bw.outputs[0],mult.inputs[0])
    snap=n.new('ShaderNodeMath');snap.operation='ROUND';link.new(mult.outputs[0],snap.inputs[0])
    divide=n.new('ShaderNodeMath');divide.operation='DIVIDE';divide.inputs[1].default_value=9;link.new(snap.outputs[0],divide.inputs[0])
    distance=n.new('ShaderNodeMapRange');distance.name='Keep distant fog continuous'
    distance.inputs['From Min'].default_value=5;distance.inputs['From Max'].default_value=28
    distance.inputs['To Min'].default_value=.16;distance.inputs['To Max'].default_value=0
    link.new(render.outputs['Depth'],distance.inputs['Value'])
    mix=n.new('ShaderNodeMixRGB');mix.name='Restrained near-field broad tones';mix.location=(-250,250)
    link.new(distance.outputs[0],mix.inputs[0]);link.new(mono.outputs[0],mix.inputs[1]);link.new(divide.outputs[0],mix.inputs[2])
    contour=n.new('CompositorNodeGroup');contour.node_tree=copy_group(bpy.data.node_groups['DRAWN | Stable contour mask'],'FH',{})
    contour.name='Independent PERSONA contour filter';contour.inputs['Обводка: толщина'].default_value=1
    contour.inputs['Тонкие внутренние линии'].default_value=.025
    for name in ['Alpha','Normal','Depth']:link.new(render.outputs[name],contour.inputs[name])
    weight=n.new('ShaderNodeMath');weight.operation='MULTIPLY';link.new(contour.outputs[0],weight.inputs[0]);link.new(distance.outputs[0],weight.inputs[1])
    ink=n.new('ShaderNodeMixRGB');ink.name='Thin charcoal edges';ink.location=(0,250)
    ink.inputs[2].default_value=(.002,.003,.004,1)
    link.new(weight.outputs[0],ink.inputs[0]);link.new(mix.outputs[0],ink.inputs[1])
    tint=n.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=.7;tint.inputs[2].default_value=(.87,.94,1,1)
    link.new(ink.outputs[0],tint.inputs[1]);tint.location=(220,250)
    glow=n.new('CompositorNodeGlare');glow.location=(440,250)
    glow.inputs['Type'].default_value='Fog Glow'
    glow.inputs['Quality'].default_value='Medium'
    glow.inputs['Strength'].default_value=.13
    if hasattr(glow,'threshold'):glow.threshold=2.3
    elif 'Threshold' in glow.inputs:glow.inputs['Threshold'].default_value=2.3
    if hasattr(glow,'mix'):glow.mix=-.90
    link.new(tint.outputs[0],glow.inputs['Image'])
    output=n.new('NodeGroupOutput');output.location=(660,250);link.new(glow.outputs['Image'],output.inputs['Image'])
    return g


def main():
    assert Path(bpy.data.filepath).resolve()==MASTER.resolve()
    assert not bpy.data.collections.get('LOCATION | Fashion Hall'), 'Set already exists: refine it locally.'
    OUT.mkdir(parents=True,exist_ok=True)
    backup=OUT/'persona_before_fashion.blend'
    if not backup.exists():shutil.copy2(MASTER,backup)
    (OUT/'original_data.json').write_text(json.dumps(original_snapshot(),ensure_ascii=False),encoding='utf-8')
    project=bpy.data.collections[hierarchy.PROJECT]
    cat=collection('12 | Локации одежды',project)
    root=collection('LOCATION | Fashion Hall',cat)
    scene=bpy.data.scenes.new('Fashion | Hall')
    scene.collection.children.link(root)
    scene.use_fake_user=True
    scene.render.engine='BLENDER_EEVEE'
    scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
    scene.render.fps=30;scene.frame_start=1;scene.frame_end=600
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath='//../Artifacts/FashionHall/Final/frame_'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=0
    scene.eevee.taa_render_samples=64
    scene.eevee.use_raytracing=True
    scene.eevee.volumetric_samples=48
    scene.eevee.volumetric_tile_size='8'
    scene.eevee.use_volumetric_shadows=True
    scene.eevee.shadow_ray_count=2
    scene.eevee.shadow_step_count=6
    scene.eevee.use_overscan=True;scene.eevee.overscan_size=5
    view=scene.view_layers[0];view.name='Fashion | Beauty'
    view.use_pass_z=True;view.use_pass_normal=True;view.use_pass_mist=True
    view.use_pass_cryptomatte_object=True
    bpy.context.window.scene=scene
    arch=collection('FH | Архитектура',root)
    people=collection('FH | Ангелы',root)
    lights=collection('FH | Свет и атмосфера',root)
    cameras=collection('FH | Камеры',root)
    tech=collection('FH | Техническое',root)
    concrete=material('FH | Charcoal concrete',(.145,.155,.17),.94,.032)
    dark=material('FH | Foreground monolith',(.065,.071,.082),.92,.023)
    floor=material('FH | Quiet wet stone',(.045,.052,.062),.27,.018)
    floor.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.08
    white=material('FH | Window light',(.75,.8,.88),.9)
    bsdf=white.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Emission Color'].default_value=(.84,.92,1,1);bsdf.inputs['Emission Strength'].default_value=5
    box('FH | Continuous floor',(0,30,-.24),(49,73,.48),floor,arch)
    box('FH | Ceiling',(0,30,30.5),(50,74,1),concrete,arch)
    box('FH | Rear enclosure',(0,-6.5,15),(50,1,30),concrete,arch)
    box('FH | Right perimeter',(24.5,30,15),(1,72,30),concrete,arch)
    # Thick, physically filled walls, with actual glazed luminous openings.
    for j,y in enumerate([-6,12,30,48,66]):
        box(f'FH | West pier {j}',(-24,y,15),(1.6,3,30),concrete,arch,.035)
    for j,y in enumerate([3,21,39,57]):
        for z,h in [(1.0,2),(14.75,1.5),(29.1,1.8)]:
            box(f'FH | West spandrel {j} {z}',(-24,y,z),(1.6,15,h),concrete,arch)
        for k,(z,h) in enumerate([(8,12),(21.85,12.7)]):
            box(f'FH | West light {j} {k}',(-24.87,y,z),(.12,15,h),white,arch)
            area(f'FH | West softbox {j} {k}',(-23.1,y,z),(-5,y+4,z-2),13000,12,h-1,lights)
    for j,x in enumerate([-24,-12,0,12,24]):
        box(f'FH | North pier {j}',(x,66,15),(3,1.6,30),concrete,arch,.035)
    for j,x in enumerate([-18,-6,6,18]):
        for z,h in [(1,2),(15,2),(29.5,1)]:
            box(f'FH | North spandrel {j} {z}',(x,66,z),(9,1.6,h),concrete,arch)
        for k,(z,h) in enumerate([(8,12),(22.5,13)]):
            box(f'FH | North light {j} {k}',(x,66.87,z),(9,.12,h),white,arch)
            area(f'FH | North softbox {j} {k}',(x,65,z),(x,35,z-3),6500,7,h-1,lights)
    for j,y in enumerate([24,48]):
        box(f'FH | Monumental inner pier {j}',(-10.5,y,15),(3.5,4,30),concrete,arch,.04)
    wall=box('FH | Foreground wall',(15.225,2,15),(17.55,6,30),dark,arch,.025)
    wall['compositing_role']='Foreground occluder beside future filmed person'
    wall.pass_index=2
    area('FH | Ceiling bounce',(0,25,27),(0,22,0),6500,35,50,lights)
    area('FH | Gentle foreground fill',(2,-3,9),(7,0,1.5),420,12,12,lights)
    world=bpy.data.worlds.new('FH | Cold void');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.15,.18,.23,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.055
    world.mist_settings.start=8;world.mist_settings.depth=65
    scene.world=world
    fog=bpy.data.materials.new('FH | Depth haze');fog.use_nodes=True
    fog.node_tree.nodes.clear()
    v=fog.node_tree.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value=.019
    v.inputs['Color'].default_value=(.57,.64,.73,1)
    v.inputs['Anisotropy'].default_value=.25
    out=fog.node_tree.nodes.new('ShaderNodeOutputMaterial');fog.node_tree.links.new(v.outputs['Volume'],out.inputs['Volume'])
    volume=box('FH | Atmospheric volume',(0,30,15),(49,73,30),fog,lights)
    volume.display_type='WIRE';volume['surface_audit']='Volume boundary, no surface shader'
    # Library source is a faithful independent copy; only its material is changed.
    asset,asset_rig=clone_character(bpy.data.collections['PERSONA'],bpy.data.collections['02 | Персонажи'],'ANGEL')
    black=material('ANGEL | Matte black',(.0025,.003,.004),1)
    black.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.08
    for o in asset.all_objects:
        if o.type=='MESH' and o.name.endswith((' | Body',' | Head')):
            o.data.materials.clear();o.data.materials.append(black)
    asset['description']='Stock ANGEL: independent PERSONA copy, original rig and proportions, black material.'
    specs=[((-2.5,7),(.12,1),.55,52,0), ((-2,22),(-.85,.25),.56,49,13),
           ((6,29),(-.5,1),.61,50,31), ((-16,34),(.7,.35),.54,54,9),
           ((2,43),(-1,.1),.58,51,22), ((-6,53),(.9,-.2),.53,55,41),
           ((12,57),(-.8,-.3),.57,53,17)]
    for idx,(start,direction,speed,period,phase) in enumerate(specs):
        col,rig=clone_character(asset,people,'FH Angel '+chr(65+idx))
        animate_angel(col,rig,idx,start,direction,speed,period,phase)
    base=empty('FH | Camera composition',cameras,(7,-6,1.55))
    base.rotation_euler=Vector((-.208,.978,.165)).to_track_quat('-Z','Y').to_euler()
    base['handheld_strength']=1.0
    base.id_properties_ui('handheld_strength').update(min=0,max=1,description='0 = locked camera; 1 = restrained handheld')
    shake=empty('FH | Handheld motion',cameras);shake.parent=base
    for f in range(1,602,3):
        t=(f-1)/30
        shake.location=(.006*math.sin(t*1.7)+.002*math.sin(t*8.1),.004*math.sin(t*2.1+.4),.003*math.sin(t*1.1))
        shake.rotation_euler=(.0018*math.sin(t*1.3)+.0006*math.sin(t*7.5),.0022*math.sin(t*1.05+.7)+.0005*math.sin(t*9.2),.0012*math.sin(t*.8+1.4))
        shake.keyframe_insert('location',frame=f);shake.keyframe_insert('rotation_euler',frame=f)
    shake.animation_data.action.name='FH | Deterministic handheld 20 seconds'
    data=bpy.data.cameras.new('FH | Hero lens');data.lens=35;data.sensor_width=36;data.clip_start=.05;data.clip_end=200
    camera=bpy.data.objects.new('FH | Main camera',data);cameras.objects.link(camera);camera.parent=base
    c=camera.constraints.new('COPY_TRANSFORMS');c.name='Handheld strength';c.target=shake;c.owner_space='LOCAL';c.target_space='LOCAL'
    d=c.driver_add('influence').driver;d.expression='strength'
    var=d.variables.new();var.name='strength';var.targets[0].id=base;var.targets[0].data_path='["handheld_strength"]'
    scene.camera=camera
    mark=empty('FH | Future person floor mark',tech,(7.3,-1.5,0))
    mark['purpose']='Future 2D footage placement only; no video or human placeholder inserted.'
    mark['reference_height_m']=1.8
    tech['compositing_notes']='Cryptomatte object masks: FH | Foreground wall and the individual angels. Camera motion is editable and can be disabled for footage matching.'
    image=bpy.data.images.load('D:/browser_save/photo_2026-11-10_00-00-45.jpg',check_existing=True)
    image.name='FH | Clothing reference';image.pack();image.use_fake_user=True
    compositor(scene)
    scene['purpose']='Clothing film set; separate from Unreal game locations'
    scene['asset_policy']='Library sources are independent of all location copies.'
    scene['preview_frame']=1
    scene.frame_set(1)
    text=bpy.data.texts.new('Fashion | Hall — инструкция')
    text.write('ПРОЕКТ ОДЕЖДЫ — FASHION HALL\n\nОткройте сцену Fashion | Hall. Камера: FH | Main camera.\n20 секунд, 1–600, 30 fps, 1920×1080.\nF12 — кадр; Ctrl+F12 — анимация. Рендер работает с отключённым autoexec.\nFH | Camera composition → handheld_strength: 0 неподвижно, 1 ручная камера.\nИсходный ANGEL находится в 02 | Персонажи; он скрыт флажком коллекции.\nВ постановке семь независимых копий, у каждой собственный Walk cycle в NLA и Path для перемещения.\nМаршруты и циклы можно продлевать; цикл всей постановки не замкнут.\nРиг PERSONA сохранён: IK стоп Bone.004.L/R, полюса Bone.003.L/R; IK кистей Bone.014.L/R.\n2D-персонаж пока не добавлен. Его ориентир — FH | Future person floor mark справа.\nДля будущего совмещения доступны Depth, Mist, Normal, Cryptomatte Object.\nСогласовать объектив, размер, перспективу, контакт и движение с фактическим видео.\nФильтр FH | DRAWN atmosphere использует самостоятельную копию контура PERSONA, сохраняет отражения и плавный туман.\nМатериалы и постановочный стиль независимы от игры.\nВсе ассеты для локаций дублируйте с независимыми изменяемыми данными; стоковые исходники не редактируйте.\n')
    text.use_module=False
    hierarchy.organize()
    for vl in bpy.data.scenes[hierarchy.SCENE].view_layers:
        chars=vl.layer_collection.children[hierarchy.PROJECT].children['02 | Персонажи']
        chars.children['ANGEL'].exclude=True
    # Style and helper sources are saved for manual use only.
    t=bpy.data.texts.new('Fashion | Authoring source.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    report=hierarchy.check()
    baseline=json.loads((OUT/'original_data.json').read_text(encoding='utf-8'))
    assert original_snapshot(baseline.keys())==baseline, 'Original authored data changed'
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
    (OUT/'author_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('FASHION_AUTHOR_OK '+str(MASTER),flush=True)


if __name__=='__main__':
    main()
