"""Replace the failed indoor reading with an exterior city; retarget recorded gait."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy
import math
import json
import sys
import shutil
import random
from pathlib import Path
from mathutils import Matrix, Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Artifacts/FashionCity';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box, material, area, empty, curves, mesh_bounds
import organize_blender_hierarchy as hierarchy


def emissive(name,strength):
    m=material(name,(.60,.65,.72),.6)
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Emission Color'].default_value=(.82,.9,1,1)
    p.inputs['Emission Strength'].default_value=strength
    return m


def cable(name,points,thickness,mat,col):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=thickness;data.bevel_resolution=1
    sp=data.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    o=bpy.data.objects.new(name,data);col.objects.link(o);data.materials.append(mat)
    return o


def make_city(s):
    arch=bpy.data.collections['FH | Архитектура'];lights=bpy.data.collections['FH | Свет и атмосфера']
    # Remove only the rejected set's architecture/lighting, retaining floor and hero wall.
    keep={'FH | Continuous floor','FH | Foreground wall','FH | Atmospheric volume'}
    for col in [arch,lights]:
        for obj in list(col.objects):
            if obj.name in keep:continue
            assert obj.name.startswith('FH | ') and all(c==col for c in obj.users_collection)
            bpy.data.objects.remove(obj,do_unlink=True)
    building_col=bpy.data.collections.new('CITY | Здания');arch.children.link(building_col)
    detail_col=bpy.data.collections.new('CITY | Улица и аналоговая техника');arch.children.link(detail_col)
    concrete=bpy.data.materials['FH | Charcoal concrete']
    concrete.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.075,.085,.10,1)
    concrete.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    inset=material('CITY | Black recesses',(.012,.016,.022),.85)
    edge=material('CITY | Aged concrete edges',(.13,.14,.16),.86)
    glass=material('CITY | Dead glass',(.017,.023,.031),.25)
    metal=material('CITY | Painted analogue hardware',(.028,.033,.04),.76)
    dim=emissive('CITY | Occasional occupied windows',1.3)
    white=emissive('CITY | Overexposed white light',28)
    floor=bpy.data.objects['FH | Continuous floor']
    floor.location=(0,137,-.25);floor.dimensions=(260,302,.5)
    # Coarse, water-smeared reflections, not a mirror or additional overlapping floor.
    fm=bpy.data.materials['FH | Quiet wet stone'];nd=fm.node_tree.nodes;li=fm.node_tree.links
    bs=nd['Principled BSDF'];bs.inputs['Base Color'].default_value=(.028,.032,.04,1);bs.inputs['Metallic'].default_value=.12
    tex=nd.new('ShaderNodeTexCoord');noise=nd.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.18;noise.inputs['Detail'].default_value=2
    li.new(tex.outputs['Object'],noise.inputs['Vector'])
    rough=nd.new('ShaderNodeValToRGB');rough.color_ramp.elements[0].position=.35;rough.color_ramp.elements[0].color=(.095,.095,.095,1)
    rough.color_ramp.elements[1].position=.65;rough.color_ramp.elements[1].color=(.29,.29,.29,1)
    li.new(noise.outputs['Fac'],rough.inputs['Fac']);li.new(rough.outputs['Color'],bs.inputs['Roughness'])
    for n in nd:
        if n.type=='BUMP':n.inputs['Distance'].default_value=.012;n.inputs['Strength'].default_value=.22
    # Right side becomes the base of an actual tower, not an interior partition.
    wall=bpy.data.objects['FH | Foreground wall'];wall.location=(30.225,11.5,49.9);wall.dimensions=(47.55,25,100)
    wall['city_solid']=True
    wm=wall.data.materials[0];wp=wm.node_tree.nodes['Principled BSDF'];wp.inputs['Base Color'].default_value=(.075,.083,.095,1)
    # Architectural joints are shallow depressions in the material, not floating decals.
    wn=wm.node_tree.nodes;wl=wm.node_tree.links
    coord=wn.new('ShaderNodeTexCoord');sep=wn.new('ShaderNodeSeparateXYZ');wl.new(coord.outputs['Object'],sep.inputs[0])
    wave=wn.new('ShaderNodeMath');wave.operation='PINGPONG';wave.inputs[1].default_value=1.5;wl.new(sep.outputs['Z'],wave.inputs[0])
    joint=wn.new('ShaderNodeMath');joint.operation='LESS_THAN';joint.inputs[1].default_value=.012;wl.new(wave.outputs[0],joint.inputs[0])
    bump=wn.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.014;bump.invert=True
    wl.new(joint.outputs[0],bump.inputs['Height']);wl.new(bump.outputs['Normal'],wp.inputs['Normal'])
    rng=random.Random(1729)
    buildings=[('Civic block',(-25,46),(34,28),62),('Ministry',(-42,103),(30,34),108),
               ('Exchange',(-7,112),(18,28),47),('Housing slab',(-63,174),(48,30),94),
               ('Signal tower',(11,191),(25,26),125),('Remote offices',(-22,224),(29,32),138),
               ('East block',(52,87),(37,48),83),('East tower',(57,179),(30,32),154),
               ('Outer west',(-94,72),(34,50),77)]
    for label,(x,y),(w,d),h in buildings:
        main=box('CITY | '+label,(x,y,h/2-.1),(w,d,h),concrete,building_col,.045)
        main['city_solid']=True
        # One setback crown and utility mass establish a recognizable roofline.
        box('CITY | '+label+' crown',(x-.5,y+1,h+1.6),(w*.85,d*.8,3.4),inset,building_col,.025)
        box('CITY | '+label+' rooftop plant',(x+w*.17,y,h+5),(w*.25,d*.3,3.4),metal,building_col)
        front=y-d/2
        # Thin floor reveals and sparse windows: facade rhythm, not skeletal beams.
        for level in range(3,int(h-1),4):
            box(f'CITY | {label} floor {level}',(x,front-.045,level),(w-.18,.09,.14),inset,building_col)
        for z in range(5,int(h-4),8):
            for j in range(max(1,int(w/4.5))):
                xx=x-w/2+2.3+j*4.5
                box(f'CITY | {label} window {z} {j}',(xx,front-.10,z),(1.5,.12,2.6),dim if rng.random()<.12 else glass,building_col)
        # Broad recessed service level grounds the building in a public street.
        box('CITY | '+label+' base',(x,front-.25,1.4),(w,.5,2.8),inset,building_col)
    # Tall white incisions in the near facade, broken across several floors.
    for j,x in enumerate([-37,-26.5,-15]):
        box(f'CITY | White vertical recess {j}',(x,31.63,24),(2.4,.28,38),inset,building_col)
        for k,(z,h) in enumerate([(8,10),(24,12),(42,9)]):
            box(f'CITY | White incision {j} {k}',(x,31.45,z),(.52 if j!=1 else .95,.06,h),white,building_col)
        area(f'CITY | Incision spill {j}',(x,30.9,12),(x+8,10,0),1800,1,17,lights)
    # Pedestrian plinth, raised sidewalks and a long street axis.
    box('CITY | Civic pedestrian platform',(-26,29.7,.10),(36,4,.20),edge,detail_col)
    for x in [-8.1,19.5]:
        box('CITY | Road kerb '+str(x),(x,96,.09),(.18,130,.18),edge,detail_col)
    for z in [.04,.08,.12,.16]:
        box('CITY | Low approach step '+str(z),(-16,27.2+z*8,z/2),(6,.30,z),edge,detail_col)
    # Distant physical boundaries beyond the city, never invisible colliders.
    for name,pos,size in [('West',(-126,137,3),(4,300,6)),('East',(126,137,3),(4,300,6)),
                          ('North',(0,286,3),(256,4,6)),('South',(0,-12,3),(256,2,6))]:
        box('CITY | District retaining wall '+name,pos,size,concrete,building_col)
    # A large, outdated public screen; silent waiting rather than colorful futurism.
    box('CITY | Public display housing',(-15.4,31.16,12),(9.6,.7,7.2),metal,detail_col,.055)
    screen=emissive('CITY | Analogue public screen',2.8);sn=screen.node_tree.nodes;sl=screen.node_tree.links
    tc=sn.new('ShaderNodeTexCoord');vm=sn.new('ShaderNodeVectorMath');vm.operation='SCALE';vm.inputs[3].default_value=180
    sl.new(tc.outputs['Generated'],vm.inputs[0]);sep2=sn.new('ShaderNodeSeparateXYZ');sl.new(vm.outputs[0],sep2.inputs[0])
    sine=sn.new('ShaderNodeMath');sine.operation='SINE';sl.new(sep2.outputs['Z'],sine.inputs[0])
    mul=sn.new('ShaderNodeMath');mul.operation='MULTIPLY_ADD';mul.inputs[1].default_value=.035;mul.inputs[2].default_value=.14
    sl.new(sine.outputs[0],mul.inputs[0]);sl.new(mul.outputs[0],sn['Principled BSDF'].inputs['Emission Strength'])
    box('CITY | Recessed screen glass',(-15.4,30.77,12),(8.8,.06,6.4),screen,detail_col)
    text_data=bpy.data.curves.new('CITY | WAIT message','FONT');text_data.body='PLEASE WAIT';text_data.align_x='CENTER';text_data.size=.58;text_data.extrude=.001
    text=bpy.data.objects.new('CITY | Public message',text_data);detail_col.objects.link(text);text.location=(-15.4,30.70,11.8);text.rotation_euler.x=math.pi/2;text_data.materials.append(dim)
    # Monumental screen, ordinary small cameras, speakers, exposed hanging cables.
    for i,(x,y,z) in enumerate([(-8.0,30.8,5.2),(6.1,7,5.5)]):
        box(f'CITY | Camera mount {i}',(x,y,z),(.10,.40,.12),metal,detail_col)
        body=box(f'CITY | Surveillance camera {i}',(x-.18,y-.25,z-.08),(.22,.55,.23),edge,detail_col,.025)
        body.rotation_euler.x=math.radians(-15)
        box(f'CITY | Black camera face {i}',(x-.18,y-.54,z-.15),(.16,.035,.13),inset,detail_col)
    for i,(x,y) in enumerate([(-7.5,30),(18.4,51)]):
        box(f'CITY | Speaker pole {i}',(x,y,3.4),(.12,.12,6.8),metal,detail_col)
        for z in [5.9,6.4]:
            box(f'CITY | Old loudspeaker {i} {z}',(x,y-.16,z),(.4,.32,.34),metal,detail_col,.025)
            box(f'CITY | Speaker grille {i} {z}',(x,y-.335,z),(.32,.035,.24),inset,detail_col)
    for j in range(3):
        p0=Vector((-8,33+j*.4,17+j*.25));p1=Vector((6.5,6+j*.4,13+j*.25))
        pts=[]
        for i in range(25):
            t=i/24;p=p0.lerp(p1,t);p.z-=2.5*4*t*(1-t);pts.append(p)
        cable(f'CITY | Sagging service cable {j}',pts,.024,metal,detail_col)
    for i,(x,y) in enumerate([(-6,29),(17.5,42),(-7,76)]):
        box(f'CITY | Empty public bench seat {i}',(x,y,.48),(2,.48,.14),edge,detail_col,.025)
        for xx in [x-.70,x+.70]:box(f'CITY | Bench support {i} {xx}',(xx,y,.20),(.16,.36,.40),metal,detail_col)
    # Open sky, deep ground haze, and weak overhead ambient illumination.
    s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.18,.21,.26,1)
    s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.24
    area('CITY | Cloud cover',(0,80,150),(0,80,0),95000,200,200,lights).data.use_shadow=False
    area('CITY | Near wall reflected light',(0,-5,6),(7,0,2),350,5,8,lights).data.use_shadow=False
    area('CITY | Far white street light',(-5,145,38),(-5,50,0),11000,5,12,lights)
    volume=bpy.data.objects['FH | Atmospheric volume'];volume.location=(0,135,80);volume.dimensions=(258,300,160)
    fog=bpy.data.materials['FH | Depth haze'];fn=fog.node_tree.nodes;fl=fog.node_tree.links
    pv=next(n for n in fn if n.type=='PRINCIPLED_VOLUME');pv.inputs['Color'].default_value=(.62,.68,.76,1);pv.inputs['Anisotropy'].default_value=.35
    tc=fn.new('ShaderNodeTexCoord');sep=fn.new('ShaderNodeSeparateXYZ');fl.new(tc.outputs['Generated'],sep.inputs[0])
    den=fn.new('ShaderNodeMapRange');den.inputs['From Min'].default_value=0;den.inputs['From Max'].default_value=.3
    den.inputs['To Min'].default_value=.015;den.inputs['To Max'].default_value=.0018;fl.new(sep.outputs['Z'],den.inputs['Value']);fl.new(den.outputs[0],pv.inputs['Density'])
    # Planar capture retains the large off-screen lights in the wet pavement.
    pd=bpy.data.lightprobes.new('CITY | Wet street reflection','PLANE');probe=bpy.data.objects.new('CITY | Wet street reflection',pd);lights.objects.link(probe)
    probe.location=(0,60,.025);probe.scale=(120,160,1)
    if hasattr(pd,'influence_distance'):pd.influence_distance=1.5
    s.eevee.use_raytracing=True;s.eevee.shadow_pool_size='1024'
    s.eevee.volumetric_samples=64;s.eevee.volumetric_tile_size='4'
    s.eevee.volumetric_end=300;s.eevee.use_volume_custom_range=True;s.eevee.volumetric_start=.1
    s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.35
    s.camera.data.lens=30;s.camera.data.clip_end=600
    base=bpy.data.objects['FH | Camera composition'];base.rotation_euler=Vector((-.208,.978,.13)).to_track_quat('-Z','Y').to_euler()
    # The old line treatment made distant figures into pictograms; retain only a faint near contour.
    g=s.compositing_node_group
    g.nodes['Keep distant fog continuous'].inputs['To Min'].default_value=.045
    g.nodes['Independent PERSONA contour filter'].inputs['Тонкие внутренние линии'].default_value=.008
    s['purpose']='Outdoor brutalist city for clothing film: industrial dissociation'


def recorded_samples(s):
    tech=bpy.data.collections['FH | Техническое']
    source=bpy.data.objects['Library · SK_Persona_Rig']
    rig=source.copy();rig.data=source.data.copy();rig.animation_data_clear()
    rig.name='CITY | Recorded gait source rig';rig.data.name='CITY | Recorded gait source skeleton';tech.objects.link(rig)
    rig.animation_data_create();action=bpy.data.actions['P_MF_Unarmed_Walk_Fwd.001'].copy();action.name='CITY | Recorded walk source';action.use_fake_user=True
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
    samples=[]
    for f in range(1,48):
        s.frame_set(f);bpy.context.view_layer.update()
        mats={p.name:p.matrix.copy() for p in rig.pose.bones}
        root=mats['root'].translation.copy()
        for mat in mats.values():mat.translation-=root
        samples.append(mats)
    # Translation retained separately to determine a physically matching stride length.
    s.frame_set(1);p1=rig.pose.bones['root'].head.copy()
    s.frame_set(47);p2=rig.pose.bones['root'].head.copy()
    travel=(p2-p1).length
    rig.hide_set(True);rig.hide_render=True
    return rig,rest,samples,travel


def sample_pose(samples,t):
    t=max(0,min(46,t));a=int(t);b=min(46,a+1);f=t-a
    return {name:samples[a][name].lerp(samples[b][name],f) for name in samples[0]}


def retarget(s):
    source,rest,samples,total_travel=recorded_samples(s)
    specs=[((-5,13),(.4,1),.96,68,0),((0,24),(-1,0),.91,72,17),
           ((-4,56),(-.18,1),.92,70,42),((-22,16),(.9,.25),.86,76,29),
           ((-2,80),(1,.3),.88,74,11),((-22,70),(1,0),.90,71,54),((5,145),(-1,.15),.83,78,37)]
    report=[]
    for i,(start,direction,speed,period,phase) in enumerate(specs):
        name='FH Angel '+chr(65+i);rig=bpy.data.objects[name+' | Rig'];root=bpy.data.objects[name+' | Path']
        old=[]
        for obj in [rig,root]:
            if obj.animation_data:
                if obj.animation_data.action:old.append(obj.animation_data.action)
                old.extend(st.action for tr in obj.animation_data.nla_tracks for st in tr.strips if st.action)
                obj.animation_data_clear()
        for a in set(old):
            if a.name.startswith('FH Angel '):bpy.data.actions.remove(a)
        root.location=(0,0,root.location.z);root.rotation_euler=(0,0,0)
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
        target=rig.data.bones
        ax=target['Bone.012.L'].head_local.x/rest['hand_l'].translation.x
        ay=ax*rig.scale.x/rig.scale.y
        az=(target['Bone.005'].head_local.z-target['Bone.004.L'].head_local.z)/(rest['pelvis'].translation.z-rest['foot_l'].translation.z)
        bz=target['Bone.004.L'].head_local.z-az*rest['foot_l'].translation.z
        S=Matrix.Diagonal(Vector((ax,ay,az)));Si=S.inverted()
        def point(v):return Vector((v.x*ax,v.y*ay,v.z*az+bz))
        def pose_matrix(src_name,target_name,mat,bob=0):
            delta=S@mat.to_3x3()@rest[src_name].to_3x3().inverted()@Si
            rot=(delta@target[target_name].matrix_local.to_3x3()).to_quaternion().to_matrix().to_4x4()
            rot.translation=point(mat.translation)+Vector((0,0,bob))
            return rot
        native=root.scale.x*rig.scale.y
        gain=speed*(period/30)/(total_travel*ay*native)
        controls=['Bone.005','Bone.006','Bone.007','Bone.011','Bone.008.L','Bone.008.R',
                  'Bone.004.L','Bone.004.R','Bone.003.L','Bone.003.R','Bone.014.L','Bone.014.R','Bone.013.L','Bone.013.R']
        minfoot={side:min(m['foot_'+side].translation.z for m in samples) for side in ['l','r']}
        for f in range(1,period+2):
            s.frame_set(f)
            mats=sample_pose(samples,(f-1)*46/period)
            bob=.035*math.cos(8*math.pi*(f-1)/period)
            for src,dst in [('pelvis','Bone.005'),('spine_01','Bone.006'),('spine_02','Bone.007'),('head','Bone.011'),('clavicle_l','Bone.008.L'),('clavicle_r','Bone.008.R')]:
                rig.pose.bones[dst].matrix=pose_matrix(src,dst,mats[src],bob)
                bpy.context.view_layer.update()
            for side,sign in [('l',1),('r',-1)]:
                upper=side.upper();footname='Bone.004.'+upper
                foot=mats['foot_'+side];matrix=pose_matrix('foot_'+side,footname,foot)
                pos=matrix.translation
                pos.x=.35*target[footname].head_local.x+.65*pos.x
                pos.y=(foot.translation.y-rest['foot_'+side].translation.y)*ay*gain
                # Recorded heel/toe timing is preserved; soften only the tall retargeted lift.
                pos.z=target[footname].head_local.z+max(0,foot.translation.z-minfoot[side])*az*.48
                matrix.translation=pos
                # The source foot bone points downward, while the IK control points forward.
                # Limit roll to retain the capsule-like PERSONA foot shape near the ground.
                q=target[footname].matrix_local.to_quaternion().slerp(matrix.to_quaternion(),.38)
                matrix=q.to_matrix().to_4x4();matrix.translation=pos
                rig.pose.bones[footname].matrix=matrix
                knee=point(mats['calf_'+side].translation)
                hip=point(mats['thigh_'+side].translation)
                knee.y=(knee.y)*gain
                center=(hip+pos)*.5;offset=(knee-center);offset.z=0
                if offset.length<.05:offset=Vector((0,-1,0))
                pole=target['Bone.003.'+upper].matrix_local.copy();pole.translation=knee+offset.normalized()*1.1
                rig.pose.bones['Bone.003.'+upper].matrix=pole
                handname='Bone.014.'+upper
                handmat=pose_matrix('hand_'+side,handname,mats['hand_'+side],bob)
                # Avoid the exaggerated raised elbows of the previous synthetic cycle.
                handmat.translation.x*=.9
                rig.pose.bones[handname].matrix=handmat
                bpy.context.view_layer.update()
                elbow=point(mats['lowerarm_'+side].translation)+Vector((0,0,bob))
                shoulder=point(mats['upperarm_'+side].translation)+Vector((0,0,bob))
                mid=(shoulder+handmat.translation)*.5;v=elbow-mid
                if v.length<.1:v=Vector((sign,.5,0))
                pm=target['Bone.013.'+upper].matrix_local.copy();pm.translation=elbow+v.normalized()*.9
                rig.pose.bones['Bone.013.'+upper].matrix=pm
            bpy.context.view_layer.update()
            for n in controls:
                rig.pose.bones[n].keyframe_insert('location',frame=f)
                rig.pose.bones[n].keyframe_insert('rotation_quaternion',frame=f)
        action=rig.animation_data.action;action.name=name+' | Recorded natural walk';action.use_fake_user=True
        for fc in curves(action):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
        rig.animation_data.action=None
        track=rig.animation_data.nla_tracks.new();track.name='Recorded walking, two strides'
        strip=track.strips.new(action.name,1-phase,action);strip.action_frame_start=1;strip.action_frame_end=period+1
        strip.repeat=math.ceil((601+phase)/period)+1;strip.blend_type='REPLACE';strip.extrapolation='NOTHING'
        length=math.hypot(*direction);dx,dy=[v/length for v in direction];root.rotation_euler.z=math.atan2(dx,-dy)
        for f in [1,601]:
            root.location.x=start[0]+dx*speed*(f-1)/30;root.location.y=start[1]+dy*speed*(f-1)/30
            root.keyframe_insert('location',frame=f)
        root.animation_data.action.name=name+' | City route'
        for fc in curves(root.animation_data.action):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
        root['speed_m_s']=speed;root['cycle_frames']=period;root['phase_frames']=phase
        root['route_start']=list(start);root['route_direction']=[dx,dy];root['gait_source']=action.name
        root['gait_type']='Recorded two-stride motion retargeted to original IK controls'
        report.append({'actor':name,'source_travel':total_travel,'stride_gain':gain,'period':period})
    (OUT/'retarget.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


def main():
    backup=OUT/'persona_before_city_revision.blend'
    if not backup.exists():shutil.copy2(PERSONA_MASTER,backup)
    s=bpy.data.scenes.get('Fashion | Hall')
    assert s is not None,'City revision already applied; edit locally.'
    bpy.context.window.scene=s
    make_city(s)
    retarget(s)
    s.name='Fashion | City';bpy.data.collections['LOCATION | Fashion Hall'].name='LOCATION | Fashion City'
    s.render.filepath='//../Artifacts/FashionCity/Final/frame_'
    s.frame_set(1)
    # Adapt the already independent compositor to the renamed render layer/scene.
    readme=bpy.data.texts.get('Fashion | Hall — инструкция');readme.name='Fashion | City — инструкция';readme.clear()
    readme.write('FASHION | CITY — INDUSTRIAL DISSOCIATION\n\nОткрытая городская площадь и улицы между монолитными зданиями, без общего потолка.\n1920×1080, 30 fps, 1–600. Справа оставлено место будущего видео.\nFH | Camera composition → handheld_strength: 0 неподвижно, 1 слабая ручная камера.\nСемь независимых ANGEL используют записанный клип ходьбы, перенесённый на штатные IK-контроллеры.\nДва шага каждой ногой в цикле, разные фазы и темп. Исходная запись сохранена в Техническом.\nИсходный ANGEL в 02 | Персонажи остаётся отдельным скрытым ассетом.\nНовые здания и городская техника находятся в подкатегориях Архитектуры.\nРеференс упакован. Текстуры поверхности процедурные, внешних файлов не требуют.\nF12 — кадр, Ctrl+F12 — анимация. Все скрипты только для ручного запуска.\n')
    t=bpy.data.texts.new('Fashion | City authoring.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
    hierarchy.organize();hierarchy.check()
    bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
    print('FASHION_CITY_SAVED',flush=True)


if __name__=='__main__':main()
