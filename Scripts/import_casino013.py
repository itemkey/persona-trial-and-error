"""Import verified master resources, then place physical stations in Casino."""
import unreal as u,json,re,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_text(encoding='utf-8'))
L=u.EditorAssetLibrary;T=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary;E=u.get_editor_subsystem(u.EditorActorSubsystem);LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
DEST='/Game/Persona/Casino'
REUSE='-CasinoReuseAssets' in u.SystemLibrary.get_command_line()
CLERK_ONLY='-CasinoReimportClerk' in u.SystemLibrary.get_command_line()
def cls(n):return u.load_class(None,'/Script/PersonaTrial.'+n)
def save(a):
    if not L.save_loaded_asset(a,False):raise RuntimeError('Save failed '+a.get_path_name())
def data(name,typ):
    a=u.load_asset(DEST+'/'+name)
    if a:return a
    f=u.DataAssetFactory();f.set_editor_property('data_asset_class',cls(typ));return T.create_asset(name,DEST,cls(typ),f)
mats={}
for name,r in D['materials'].items():
    n='M_'+re.sub('[^A-Za-z0-9_]','_',name);a=u.load_asset(DEST+'/'+n) or T.create_asset(n,DEST,u.Material,u.MaterialFactoryNew());M.delete_all_material_expressions(a)
    c=M.create_material_expression(a,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*r['color'][:3],1));M.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
    v=M.create_material_expression(a,u.MaterialExpressionConstant);v.set_editor_property('r',.8);M.connect_material_property(v,'',u.MaterialProperty.MP_ROUGHNESS);a.set_editor_property('two_sided',True);M.set_material_usage(a,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES);M.recompile_material(a);save(a);mats[name]=a
meshes={}
for name,r in D['meshes'].items():
    if REUSE:
        meshes[name]=u.load_asset(DEST+'/Meshes/'+name)
        if not meshes[name]:raise RuntimeError('Missing cached mesh '+name)
        continue
    options=u.FbxImportUI();options.import_as_skeletal=False;options.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;options.automated_import_should_detect_type=False;options.import_materials=False;options.import_textures=False
    opt=options.static_mesh_import_data;opt.combine_meshes=True;opt.auto_generate_collision=False;opt.convert_scene=True;opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Casino013'/(name+'.fbx'));task.destination_path=DEST+'/Meshes';task.destination_name=name;task.automated=True;task.replace_existing=True;task.save=True;task.options=options;task.factory=u.FbxFactory();T.import_asset_tasks([task])
    mesh=u.load_asset(DEST+'/Meshes/'+name)
    if not mesh:raise RuntimeError('Missing mesh '+name)
    for i,mat in enumerate(r['materials']):mesh.set_material(i,mats[mat])
    SM.remove_collisions(mesh)
    if name=="SM_Chip":SM.add_simple_collisions(mesh,u.ScriptingCollisionShapeType.BOX)
    mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag",u.CollisionTraceFlag.CTF_USE_DEFAULT if name=="SM_Chip" else u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    save(mesh);meshes[name]=mesh
skeleton=u.load_asset('/Game/Persona/Characters/SK_Persona_Skeleton');clips={}
for kind in D['animations']+['Seated','Driving']:
    if REUSE and CLERK_ONLY and kind in {'Seated','Driving'}:continue
    if REUSE and (kind not in {'CashierIdle','CashierExchange'} if CLERK_ONLY else kind not in {'Seated','Driving'}):
        clips[kind]=u.load_asset(DEST+'/Animations/A_Casino_'+kind)
        if not clips[kind]:raise RuntimeError('Missing cached clip '+kind)
        continue
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,import_mesh=False,import_as_skeletal=True,import_animations=True,import_materials=False,import_textures=False,skeleton=skeleton).items():opt.set_editor_property(k,v)
    opt.anim_sequence_import_data.set_editor_property("use_default_sample_rate",True);opt.anim_sequence_import_data.set_editor_property("snap_to_closest_frame_boundary",True)
    task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Casino013'/((('A_' if kind in {'Seated','Driving'} else 'A_Casino_')+kind)+'.fbx'));task.destination_path=('/Game/Persona/Heists' if kind in {'Seated','Driving'} else DEST)+'/Animations';task.destination_name=('A_' if kind in {'Seated','Driving'} else 'A_Casino_')+kind;task.automated=True;task.replace_existing=True;task.save=True;task.options=opt;task.factory=u.FbxFactory();T.import_asset_tasks([task])
    clip=u.load_asset(('/Game/Persona/Heists/Animations/A_' if kind in {'Seated','Driving'} else DEST+'/Animations/A_Casino_')+kind)
    if not clip:raise RuntimeError('Missing dealer animation '+kind)
    if kind not in {'Seated','Driving'}:clips[kind]=clip
assets=data('DA_CasinoAssets','PersonaCasinoAssets');assets.set_editor_property('cards',[meshes['SM_Card_%02d'%i] for i in range(52)]);assets.set_editor_property('back',meshes['SM_Card_Back']);assets.set_editor_property('chip',meshes['SM_Chip']);assets.set_editor_property('die',meshes['SM_Die']);assets.set_editor_property('wheel',meshes['SM_Wheel']);assets.set_editor_property('npc_chair',meshes['SM_NPCChair']);assets.set_editor_property('animations',clips);assets.set_editor_property('props',{k[3:]:v for k,v in meshes.items() if not k.startswith('SM_Card_')});save(assets)
chip=data('DA_CasinoChip','PersonaItemDefinition');chip.set_editor_property('display_name','Фишки казино');chip.set_editor_property('casino_chip',True);chip.set_editor_property('max_stack',999);chip.set_editor_property('mesh',meshes['SM_Chip']);chip.set_editor_property('npc_drop_chance',0);save(chip)
catalog=u.load_asset('/Game/Persona/Items/DA_ItemCatalog');items=list(catalog.get_editor_property('items'))
if chip not in items:items.append(chip);catalog.set_editor_property('items',items);save(catalog)
runpy.run_path(str(ROOT/'Scripts/import_progression.py'))
LEVEL.load_level('/Game/Persona/Maps/L_Casino')
for a in E.get_all_level_actors():
    if a.get_class() in [cls('PersonaCasinoTable'),cls('PersonaCasinoCashier')] or (a.get_class()==cls('PersonaHubObject') and a.get_editor_property('persistent_id')=='DealerStation'):E.destroy_actor(a)
off=[0,-600,-12600]
for r in D['tables']:
    a=E.spawn_actor_from_class(cls('PersonaCasinoTable'),u.Vector(*[x+y for x,y in zip(r['position'],off)]));a.set_actor_label('Physical '+r['kind']);a.set_editor_property('table_index',r['index']);a.set_editor_property('kind',r['kind'])
    if r.get('exits'):a.set_editor_property('exits',[u.Vector(*p) for p in r['exits']])
a=E.spawn_actor_from_class(cls('PersonaCasinoCashier'),u.Vector(*[x+y for x,y in zip(D['cashier'],off)]));a.set_actor_label('Casino cashier')
if D.get('cashier_actor'):a.set_editor_property('clerk_offset',u.Vector(*[x-y for x,y in zip(D['cashier_actor'],D['cashier'])]))
if not LEVEL.save_current_level():raise RuntimeError('Cannot save Casino')
trial=u.load_asset('/Game/Persona/Trials/DA_Casino');trial.set_editor_property('loot_description','Купите фишки в кассе за купюры. Сядьте за стол, выберите игру у дилера и подтвердите готовность. Для детали нужны победы в покере, блэкджеке, костях, русской рулетке и рулетке. Деталь вывезите на лифте.');save(trial)
LEVEL.load_level('/Game/Persona/Maps/L_Hub')
print('CASINO013_IMPORT_OK')
