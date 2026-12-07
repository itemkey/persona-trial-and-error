import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master
require_master()
"""Export current location collections and the master-authored progression kit."""
import bpy,bmesh,json,hashlib,re,sys,math
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'SourceArt/Progression';OUT.mkdir(parents=True,exist_ok=True)
HUB_ONLY='--hub-only' in sys.argv
CASINO_ONLY='--casino-only' in sys.argv
DATA=json.loads((OUT/'manifest.json').read_text(encoding='utf-8')) if HUB_ONLY or CASINO_ONLY else {'meshes':{},'materials':{},'maps':{}}
DATA['source_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
TEMP=bpy.data.collections.new('Progression export temporary');bpy.data.collections['11 | Техническое'].children.link(TEMP)
ACTIVE=''
def enable(l):
    own=l.name in {ACTIVE,TEMP.name}
    sub=[enable(c) for c in l.children]
    if own:
        def on(n):
            n.exclude=False
            for child in n.children:on(child)
        on(l)
    else:l.exclude=not any(sub)
    return own or any(sub)
def export(name,objects,origin=Vector(),pickup=False):
    verts=[];faces=[];slots=[];uvs=[];smooth=[];mats=[]
    deps=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        if o.type not in {'MESH','FONT','CURVE'} or o.hide_render or o.get('source_only') or o.get('casino_dynamic'):continue
        e=o.evaluated_get(deps)
        try:m=e.to_mesh()
        except RuntimeError:continue
        T=Matrix.Scale(100,4)@Matrix.Translation(-origin)@e.matrix_world
        offset=len(verts);verts.extend([list(T@v.co) for v in m.vertices]);local=[]
        for mat in m.materials:
            mat=mat or bpy.data.objects['H01 · HUB lift walking surface'].data.materials[0]
            if mat not in mats:mats.append(mat)
            local.append(mats.index(mat))
            if mat and mat.name not in DATA['materials']:
                color=list(mat.diffuse_color);emission=0
                if mat.use_nodes:
                    node=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
                    if node:color=list(node.inputs['Base Color'].default_value);emission=node.inputs['Emission Strength'].default_value
                DATA['materials'][mat.name]={'color':color,'emission':emission}
        for p in m.polygons:
            faces.append([offset+i for i in p.vertices]);slots.append(local[p.material_index] if local else 0);smooth.append(p.use_smooth)
            uvs.append([list(m.uv_layers.active.data[i].uv) for i in p.loop_indices] if m.uv_layers.active else [[verts[offset+m.loops[i].vertex_index][0]*.01,verts[offset+m.loops[i].vertex_index][1]*.01] for i in p.loop_indices])
        e.to_mesh_clear()
    if not verts:return
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces)
    for mat in mats:mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name='UVMap')
    for p,slot,coords,sm in zip(mesh.polygons,slots,uvs,smooth):
        p.material_index=slot;p.use_smooth=sm
        for i,co in zip(p.loop_indices,coords):uv.data[i].uv=co
    obj=bpy.data.objects.new(name,mesh);TEMP.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.context.scene.unit_settings.system='METRIC';bpy.context.scene.unit_settings.scale_length=.01
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')),use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE')
    DATA['meshes'][name]={'materials':[m.name for m in mats],'pickup':pickup}
    bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
for sn,key,offset in [('01 | HUB','Hub',[0,0,0]),('02 | Construction','Construction',[0,-2000,-12600]),('03 | Casino','Casino',[0,-600,-12600])]:
    if HUB_ONLY and key!='Hub':continue
    if CASINO_ONLY and key!='Casino':continue
    ACTIVE='LOCATION | '+sn.replace(' | ',' ',1)
    for stale in [n for n in DATA['meshes'] if n.startswith('SM_'+key+'_')]:del DATA['meshes'][stale]
    bpy.context.window.scene=bpy.data.scenes['00 | PERSONA'];enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
    root=bpy.data.collections['LOCATION | '+sn.replace(' | ',' ',1)]
    obs=list(root.all_objects);actors=[];used=set()
    lifts=[o for o in obs if o.type=='MESH' and any(t in o.name for t in ['HUB_LiftPlatform','lift walking surface','lift white edge','lift underside beam','lift control','HUB_Lift_Button'])]
    platform=next(o for o in lifts if 'walking surface' in o.name);origin=platform.matrix_world.translation.copy();origin.z=0
    export('SM_'+key+'_Lift',lifts,origin);used.update(lifts)
    control=next(o for o in lifts if 'control face' in o.name)
    DATA['maps'][key]={'offset':offset,'lift':[origin.x*100,-origin.y*100,origin.z*100],'control':[control.matrix_world.translation.x*100,-control.matrix_world.translation.y*100,control.matrix_world.translation.z*100],'actors':actors,'lights':[]}
    if key=='Hub':
        controls=[]
        for kind in ['terminal','depart','return']:
            group=[o for o in obs if o.get('lift_control')==kind]
            if not group:raise RuntimeError('Missing master-authored hub control: '+kind)
            # The terminal stays on the hub floor; only the arrows travel with the lift.
            pivot=bpy.data.objects['H01 · Trial terminal pivot' if kind=='terminal' else 'H01 · HUB lift control foot'].matrix_world.translation.copy();pivot.z=0
            name='SM_Hub_Control_'+kind;export(name,group,pivot);used.update(group)
            controls.append({'kind':kind,'mesh':name,'position':[pivot.x*100,-pivot.y*100,0],'lift_mounted':kind!='terminal'})
        DATA['maps'][key]['controls']=controls
        DATA['maps'][key]['arrivals']=[{'position':[o.location.x*100,-o.location.y*100,o.location.z*100],'yaw':-math.degrees(o.rotation_euler.z),'pitch':o['unreal_pitch']} for o in sorted((o for o in obs if 'persona_player_start' in o),key=lambda o:o['persona_player_start'])]
        if len(DATA['maps'][key]['arrivals'])!=4:raise RuntimeError('HUB needs four master-authored player arrival markers')
    for i,o in enumerate(obs):
        if 'gate_floor' in o:
            name='SM_'+key+'_Gate_'+str(i);export(name,[o]);actors.append({'mesh':name,'gate':int(o['gate_floor'])});used.add(o)
    for i,c in enumerate(root.children):
        all_group=[o for o in c.all_objects if o not in used and o.type in {'MESH','FONT','CURVE'} and 'Reward /' not in o.name and o.name!='D09 · Lift aperture source']
        decor=[o for o in all_group if o.type=='FONT' or o.get('unreal_no_collision')] if key=='Casino' else []
        group=[o for o in all_group if o not in decor]
        name='SM_'+key+'_'+str(i);export(name,group)
        if name in DATA['meshes']:actors.append({'mesh':name,**({'build_floor':True} if key=='Hub' and c.name=='HUB.01 | Buildable floor' else {})})
        if key=='Casino':
            name='SM_'+key+'_'+str(i)+'_Decor';export(name,decor)
            if name in DATA['meshes']:actors.append({'mesh':name,'no_collision':True})
    for o in obs:
        if o.type=='LIGHT':DATA['maps'][key]['lights'].append({'position':[o.matrix_world.translation.x*100,-o.matrix_world.translation.y*100,o.matrix_world.translation.z*100],'energy':o.data.energy,'color':list(o.data.color)})
bpy.context.window.scene=bpy.data.scenes['00 | PERSONA'];enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
if HUB_ONLY or CASINO_ONLY:
    (OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PERSONA_PROGRESSION_EXPORT_OK');sys.exit(0)
parts=[]
for label in ['vice','top','base']:
    obs=list(bpy.data.objects['Progression | Workbench '+label].children_recursive);parts+=obs;export('SM_WB_'+label,obs)
    points=[o.matrix_world@Vector(v) for o in obs for v in o.bound_box];center=sum(points,Vector())/len(points)
    export('SM_WB_'+label+'_Carry',obs,center,True)
export('SM_WB_All',parts)
money=bpy.data.objects['Progression | Banknote'];export('SM_Banknote',[money],money.matrix_world.translation,True)
sample=bpy.data.objects['Casino | Dealer shotgun draw']
DATA['dealer_animation']={'source_action':sample.animation_data.action.name,'draw_duration':sample['draw_duration'],'draw_drop_metres':sample['draw_drop'],'shot_time':sample['shot_time']}
DATA['preview_materials']={name:{'unreal_package':bpy.data.materials[name]['unreal_package'],'color':list(bpy.data.materials[name].diffuse_color),'opacity':bpy.data.materials[name]['unreal_opacity']} for name in ['M_BuildPreview','M_BuildInvalid']}
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8')
print('PERSONA_PROGRESSION_EXPORT_OK')
