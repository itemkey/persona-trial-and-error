"""Import only the current HUB, Construction, Casino and progression resources."""
import unreal as u,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Progression/manifest.json').read_text(encoding='utf-8'))
CASINO_ONLY='-ProgressionCasinoOnly' in u.SystemLibrary.get_command_line()
ONLY_GATES='-ProgressionOnlyGates' in u.SystemLibrary.get_command_line()
MAPS_ONLY='-ProgressionMapsOnly' in u.SystemLibrary.get_command_line()
HUB_ONLY='-ProgressionHubOnly' in u.SystemLibrary.get_command_line()
TERMINAL_ONLY='-ProgressionTerminalOnly' in u.SystemLibrary.get_command_line()
PLACEMENT_ONLY='-ProgressionHubPlacementOnly' in u.SystemLibrary.get_command_line()
BASE='/Game/Persona';DEST=BASE+'/Progression';LIB=u.EditorAssetLibrary;TOOLS=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary
LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);ACTORS=u.get_editor_subsystem(u.EditorActorSubsystem);MESHES=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def cls(n):return u.load_class(None,'/Script/PersonaTrial.'+n)
def save(a):
    if not LIB.save_loaded_asset(a,only_if_is_dirty=False):raise RuntimeError('Save failed '+a.get_path_name())
def asset(name,path,typ,factory):return u.load_asset(path+'/'+name) or TOOLS.create_asset(name,path,typ,factory)
def data(name,path,typ):
    f=u.DataAssetFactory();f.set_editor_property('data_asset_class',cls(typ));return asset(name,path,cls(typ),f)
def material(name,color,opacity=None,emission=0):
    if (MAPS_ONLY or ONLY_GATES or TERMINAL_ONLY or PLACEMENT_ONLY) and LIB.does_asset_exist(DEST+'/'+name):return u.load_asset(DEST+'/'+name)
    a=asset(name,DEST,u.Material,u.MaterialFactoryNew());M.delete_all_material_expressions(a)
    c=M.create_material_expression(a,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*color[:3],1));M.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=M.create_material_expression(a,u.MaterialExpressionConstant);rough.set_editor_property('r',1);M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    spec=M.create_material_expression(a,u.MaterialExpressionConstant);spec.set_editor_property('r',0);M.connect_material_property(spec,'',u.MaterialProperty.MP_SPECULAR)
    if opacity is not None:
        a.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT);a.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
        op=M.create_material_expression(a,u.MaterialExpressionConstant);op.set_editor_property('r',opacity);M.connect_material_property(op,'',u.MaterialProperty.MP_OPACITY);M.connect_material_property(c,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        e=M.create_material_expression(a,u.MaterialExpressionConstant);e.set_editor_property('r',max(.025,min(2,emission)))
        mult=M.create_material_expression(a,u.MaterialExpressionMultiply);M.connect_material_expressions(c,'',mult,'A');M.connect_material_expressions(e,'',mult,'B');M.connect_material_property(mult,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    a.set_editor_property('two_sided',True);M.set_material_usage(a,u.MaterialUsage.MATUSAGE_STATIC_LIGHTING);M.recompile_material(a);save(a);return a
materials={}
for i,(n,r) in enumerate(D['materials'].items()):materials[n]=material('M_Location_'+re.sub('[^A-Za-z0-9_]','_',n),r['color'],emission=r['emission'])
material('M_BuildPreview',[.65,.85,.85,1],.22);material('M_BuildInvalid',[.7,.12,.08,1],.3)
meshes={}
for name,r in D['meshes'].items():
    if CASINO_ONLY and not name.startswith('SM_Casino_'):continue
    if PLACEMENT_ONLY:continue
    if TERMINAL_ONLY and name!='SM_Hub_Control_terminal':continue
    if HUB_ONLY and not name.startswith('SM_Hub_'):continue
    if ONLY_GATES and not (name.startswith('SM_Construction_Gate_') or name=='SM_Construction_20'):continue
    if MAPS_ONLY and LIB.does_asset_exist(DEST+'/Meshes/'+name):meshes[name]=u.load_asset(DEST+'/Meshes/'+name);continue
    options=u.FbxImportUI();options.import_as_skeletal=False;options.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;options.automated_import_should_detect_type=False;options.import_materials=False;options.import_textures=False
    opt=options.static_mesh_import_data;opt.combine_meshes=True;opt.auto_generate_collision=False;opt.convert_scene=True;opt.generate_lightmap_u_vs=True;opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Progression'/(name+'.fbx'));task.destination_path=DEST+'/Meshes';task.destination_name=name;task.automated=True;task.replace_existing=True;task.save=True;task.options=options;TOOLS.import_asset_tasks([task])
    mesh=u.load_asset(DEST+'/Meshes/'+name)
    if not mesh:raise RuntimeError('Missing '+name)
    for i,n in enumerate(r['materials']):mesh.set_material(i,materials[n])
    MESHES.remove_collisions(mesh);body=mesh.get_editor_property('body_setup')
    if r['pickup']:MESHES.add_simple_collisions(mesh,u.ScriptingCollisionShapeType.BOX);body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_DEFAULT)
    else:body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    save(mesh);meshes[name]=mesh
if not CASINO_ONLY and not ONLY_GATES and not HUB_ONLY and not TERMINAL_ONLY and not PLACEMENT_ONLY:
    items=[]
    for i,(part,label) in enumerate([('vice','Тиски — деталь верстака'),('top','Столешница — деталь верстака'),('base','Основание — деталь верстака')],1):
        a=data('DA_WB_'+str(i),DEST,'PersonaItemDefinition');a.set_editor_property('display_name',label);a.set_editor_property('assembly_part',i);a.set_editor_property('max_stack',1);a.set_editor_property('mesh',meshes['SM_WB_'+part+'_Carry']);a.set_editor_property('carry_offset',u.Vector(65,0,-32));save(a);items.append(a)
    money=data('DA_Banknote',DEST,'PersonaItemDefinition');money.set_editor_property('display_name','Купюры');money.set_editor_property('banknote',True);money.set_editor_property('max_stack',999);money.set_editor_property('mesh',meshes['SM_Banknote']);save(money)
    # Catalog includes the new types for display; gameplay admin rejects these outside diagnostics.
    catalog=u.load_asset(BASE+'/Items/DA_ItemCatalog') or u.load_asset(BASE+'/Catalog/DA_ItemCatalog')
    if not catalog:
        for ad in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(u.TopLevelAssetPath('/Script/PersonaTrial','PersonaItemCatalog'),True):catalog=ad.get_asset();break
    if catalog:
        refs=list(catalog.get_editor_property('items'))
        for a in items+[money]:
            if a not in refs:refs.append(a)
        catalog.set_editor_property('items',refs);save(catalog)
    for map_name in ['Construction','Casino']:
        path=BASE+'/Maps/L_'+map_name
        if not LIB.does_asset_exist(path):LEVEL.new_level(path);LEVEL.save_current_level()
    for key,label,desc,part in [('Construction','Охраняемая стройка','Пройдите четыре этажа сквозь вооружённую охрану. Деталь наверху. Вывезите её на лифте. Оружие и патроны можно забрать у охраны.',1),('Casino','Казино','Победите дилера в покере, блэкджеке, костях, русской рулетке и рулетке. Для ставок нужны купюры. Деталь нужно вывезти на лифте.',2),('WorkbenchLater','Третье испытание — позже','Третья деталь верстака. Испытание появится позже.',3)]:
        a=data('DA_'+key,BASE+'/Trials','PersonaTrialDefinition');a.set_editor_property('trial_id',key);a.set_editor_property('scenario',key);a.set_editor_property('display_name',label);a.set_editor_property('loot_description',desc);a.set_editor_property('available',key!='WorkbenchLater');a.set_editor_property('reward',items[part-1]);a.set_editor_property('arrival',u.Vector(0,0,-12600))
        if key!='WorkbenchLater':a.set_editor_property('map',u.load_asset(BASE+'/Maps/L_'+key))
        find=u.PersonaTrialFind();find.set_editor_property('item',items[part-1]);find.set_editor_property('source','Верхний этаж' if part==1 else 'Пять побед у дилера' if part==2 else 'Позже');a.set_editor_property('finds',[find]);save(a)
if not ONLY_GATES and not TERMINAL_ONLY and not PLACEMENT_ONLY:
    def spawn(typ,label,loc):
        a=ACTORS.spawn_actor_from_class(typ,u.Vector(*loc));a.set_actor_label(label);a.set_editor_property('tags',['PersonaProgression']);return a
    def hubdef(name,mesh,kind):
        a=data('DA_'+name,DEST,'PersonaHubAsset');a.set_editor_property('mesh',mesh);a.set_editor_property('kind',kind);a.set_editor_property('label','Терминал' if kind==u.PersonaHubKind.TERMINAL else 'Дилер' if kind==u.PersonaHubKind.CASINO else 'Лифт');save(a);return a
    for key,r in D['maps'].items():
        if CASINO_ONLY and key!='Casino':continue
        if HUB_ONLY and key!='Hub':continue
        path=BASE+'/Maps/L_'+key
        if LIB.does_asset_exist(path):
            LEVEL.load_level(path)
            for a in ACTORS.get_all_level_actors():
                if a.get_level().get_outer().get_name()=='L_'+key and not isinstance(a,(u.WorldSettings,u.LevelScriptActor,u.Brush)):ACTORS.destroy_actor(a)
        else:LEVEL.new_level(path)
        W=u.EditorLevelLibrary.get_editor_world();W.get_world_settings().set_editor_property('default_game_mode',cls('PersonaGameMode'))
        off=r['offset']
        for ar in r['actors']:
            a=spawn(u.StaticMeshActor,ar['mesh'],off);a.static_mesh_component.set_static_mesh(meshes[ar['mesh']]);a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
            if ar.get('no_collision'):a.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            if key=='Hub' and ar.get('build_floor',ar['mesh']=='SM_Hub_1'):a.set_editor_property('tags',['PersonaProgression','PersonaBuildFloor'])
            if 'gate' in ar:a.set_editor_property('tags',['PersonaProgression','ConstructionGate'+str(ar['gate'])]);a.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
        # One moving lift belongs to the persistent hub. Other maps retain their authored well.
        if key=='Hub':
            definition=hubdef('ProgressionLift',meshes['SM_Hub_Lift'],u.PersonaHubKind.LIFT)
            a=spawn(cls('PersonaHubObject'),'ProgressionLift',[0,0,0]);a.configure(definition);a.set_editor_property('persistent_id','ProgressionLift');a.set_editor_property('separate_lift_controls',True)
            kinds={'terminal':(u.PersonaHubKind.TERMINAL,'Выбрать испытание'),'depart':(u.PersonaHubKind.LIFT_DEPART,'Отправиться на испытание'),'return':(u.PersonaHubKind.LIFT_RETURN,'Вернуться в хаб')}
            for control in r['controls']:
                kind,label=kinds[control['kind']]
                definition=hubdef('HubControl_'+control['kind'],meshes[control['mesh']],kind);definition.set_editor_property('label',label);save(definition)
                a=spawn(cls('PersonaHubObject'),'Trial terminal' if control['kind']=='terminal' else 'Lift '+control['kind'],control['position']);a.configure(definition)
                # New ID prevents combined-console saves from restoring the old lift position.
                a.set_editor_property('persistent_id','HubTrialTerminal' if control['kind']=='terminal' else 'HubControl_'+control['kind']);a.set_editor_property('lift_mounted',control['lift_mounted'])
            for i,arrival in enumerate(r['arrivals']):spawn(u.PlayerStart,'Arrival '+str(i),arrival['position']).set_actor_rotation(u.Rotator(pitch=arrival['pitch'],yaw=arrival['yaw'],roll=0),False)
            director=spawn(cls('PersonaTrialDirector'),'Trial director',[0,0,0]);director.set_editor_property('hub_spawn',u.Vector(*r['arrivals'][0]['position']));director.set_editor_property('lift_top',u.Vector(0,0,0));director.set_editor_property('lift_bottom',u.Vector(0,0,-12600));director.set_editor_property('definition',u.load_asset(BASE+'/Trials/DA_Shooting'))
            legacy=json.loads((ROOT/'SourceArt/Phase4/manifest.json').read_text(encoding='utf-8'));director.set_editor_property('npc_spawns',[u.Vector(*r['position']) for n,r in legacy['markers'].items() if 'ExitAnchor' in n])
            spawn(cls('PersonaProgression'),'Workbench progression',[0,0,0])
            if cls('PersonaHeistDirector'):spawn(cls('PersonaHeistDirector'),'Heist director',[0,0,0])
            pp=spawn(u.PostProcessVolume,'Graphic atmosphere',[0,0,0]);pp.set_editor_property('unbound',True);settings=pp.get_editor_property('settings')
            for n,value in {'auto_exposure_method':u.AutoExposureMethod.AEM_MANUAL,'auto_exposure_bias':0.,'auto_exposure_apply_physical_camera_exposure':False,'motion_blur_amount':0.,'bloom_intensity':.2}.items():settings.set_editor_property('override_'+n,True);settings.set_editor_property(n,value)
            blend=u.WeightedBlendable();blend.set_editor_property('object',u.load_asset(BASE+'/Materials/M_GraphicAtmosphere'));blend.set_editor_property('weight',1);weighted=u.WeightedBlendables();weighted.set_editor_property('array',[blend]);settings.set_editor_property('weighted_blendables',weighted);pp.set_editor_property('settings',settings)
        if key=='Casino':
            definition=hubdef('DealerStation',u.load_asset('/Engine/BasicShapes/Cube'),u.PersonaHubKind.CASINO)
            a=spawn(cls('PersonaHubObject'),'Dealer interaction',[0,off[1]-90,off[2]+100]);a.configure(definition);a.set_actor_scale3d(u.Vector(3.7,1.8,.16));a.get_editor_property('mesh').set_visibility(False);a.get_editor_property('mesh').set_collision_enabled(u.CollisionEnabled.QUERY_ONLY);a.get_editor_property('mesh').set_collision_response_to_all_channels(u.CollisionResponseType.ECR_IGNORE);a.get_editor_property('mesh').set_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY,u.CollisionResponseType.ECR_BLOCK);a.set_editor_property('persistent_id','DealerStation');a.set_editor_property('trial_object',True)
        for i,lr in enumerate(r['lights']):
            at=[lr['position'][j]+off[j] for j in range(3)];a=spawn(u.PointLight,'Light '+str(i),at);c=a.point_light_component;c.set_mobility(u.ComponentMobility.MOVABLE);c.set_editor_property('intensity',max(3000,min(400000,lr['energy']*40)));c.set_editor_property('attenuation_radius',8000 if key=='Hub' else 3000);c.set_editor_property('cast_shadows',True)
        if key=='Construction':
            nav=spawn(u.NavMeshBoundsVolume,'Construction navigation',[0,-2000,-12000]);nav.set_actor_scale3d(u.Vector(26,30,9))
        if key=='Construction':u.PersonaAssetTools.build_navigation(W)
        if not LEVEL.save_current_level():raise RuntimeError('Could not save '+path)
    LEVEL.load_level(BASE+'/Maps/L_Hub')
if PLACEMENT_ONLY:
    LEVEL.load_level(BASE+'/Maps/L_Hub');r=D['maps']['Hub'];actors=ACTORS.get_all_level_actors()
    terminal=next(a for a in actors if a.get_class()==cls('PersonaHubObject') and a.get_editor_property('persistent_id')=='HubTrialTerminal')
    terminal.set_actor_location(u.Vector(*next(c['position'] for c in r['controls'] if c['kind']=='terminal')),False,False)
    for actor in actors:
        if isinstance(actor,u.PlayerStart):ACTORS.destroy_actor(actor)
    for i,arrival in enumerate(r['arrivals']):
        actor=ACTORS.spawn_actor_from_class(u.PlayerStart,u.Vector(*arrival['position']),u.Rotator(pitch=arrival['pitch'],yaw=arrival['yaw'],roll=0));actor.set_actor_label('Arrival '+str(i))
    director=next(a for a in actors if a.get_class()==cls('PersonaTrialDirector'));director.set_editor_property('hub_spawn',u.Vector(*r['arrivals'][0]['position']))
    if not LEVEL.save_current_level():raise RuntimeError('Could not save updated hub placement')
print('PERSONA_PROGRESSION_IMPORT_OK')
