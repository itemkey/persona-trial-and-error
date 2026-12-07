"""Selective import of saved 0.16 resources; retain unrelated maps and assets."""
import unreal as u,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_bytes())
T=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary;M=u.MaterialEditingLibrary;SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);E=u.get_editor_subsystem(u.EditorActorSubsystem);DEST='/Game/Persona/Casino'
def save(a):assert L.save_loaded_asset(a,False),a.get_path_name()
def task(name,folder,opt=None):
    t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/name);t.destination_path=DEST+'/'+folder;t.destination_name=Path(name).stem;t.automated=True;t.replace_existing=True;t.save=True
    if opt:t.options=opt;t.factory=u.FbxFactory()
    T.import_asset_tasks([t]);a=u.load_asset(t.destination_path+'/'+t.destination_name);assert a,name;return a
meshes={}
for key in ['CashTray','InventoryTray','PlayingRack','Muck','RouletteBall','Wheel']:
    name='SM_'+key;r=D['meshes'][name];opt=u.FbxImportUI();opt.import_as_skeletal=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.automated_import_should_detect_type=False;opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
    mesh=task(name+'.fbx','Meshes',opt);materials=[]
    for key in r['materials']:
        n='M_'+re.sub('[^A-Za-z0-9_]','_',key);material=u.load_asset(DEST+'/'+n)
        if not material:
            material=T.create_asset(n,DEST,u.Material,u.MaterialFactoryNew());c=M.create_material_expression(material,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*D['materials'][key]['color'][:3],1));M.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR);v=M.create_material_expression(material,u.MaterialExpressionConstant);v.set_editor_property('r',.8);M.connect_material_property(v,'',u.MaterialProperty.MP_ROUGHNESS);material.set_editor_property('two_sided',True);M.set_material_usage(material,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES);M.recompile_material(material);save(material)
        materials.append(u.StaticMaterial(material_interface=material,material_slot_name=key))
    mesh.set_editor_property('static_materials',materials)
    for i in range(len(materials)):SM.set_lod_material_slot(mesh,i,0,i)
    SM.remove_collisions(mesh);mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);save(mesh);meshes[name[3:]]=mesh
assets=u.load_asset(DEST+'/DA_CasinoAssets');props=dict(assets.get_editor_property('props'));props.update(meshes);assets.set_editor_property('props',props);assets.set_editor_property('wheel',meshes['Wheel'])
animations=dict(assets.get_editor_property('animations'));skeleton=u.load_asset('/Game/Persona/Characters/SK_Persona_Skeleton')
for kind in ['TableIdle','TablePeek','TableLounge','PlayerReach','PlayerTap','PlayerStand','PlayerThrow']:
    options=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,import_mesh=False,import_as_skeletal=True,import_animations=True,import_materials=False,import_textures=False,skeleton=skeleton).items():options.set_editor_property(k,v)
    options.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True);options.anim_sequence_import_data.set_editor_property('snap_to_closest_frame_boundary',True);animations[kind]=task('A_Casino_'+kind+'.fbx','Animations',options)
assets.set_editor_property('animations',animations);sounds=dict(assets.get_editor_property('sounds'));sounds['Dry']=task('S_Table_Dry.wav','Audio');assets.set_editor_property('sounds',sounds)
assets.set_editor_property('public_inspection',u.Vector(*D['inspection']['cards']));assets.set_editor_property('dice_inspection',u.Vector(*D['inspection']['dice']));save(assets)
LEVEL.load_level('/Game/Persona/Maps/L_Casino')
for a in E.get_all_level_actors():
    if a.get_class().get_name()=='PersonaCasinoTable':
        row=next(row for row in D['tables'] if row['index']==a.get_editor_property('table_index'));a.set_editor_property('rest_hands',[u.Vector(*v) for v in row['rest_hands']])
    if a.get_class().get_name()=='PersonaCasinoCashier':a.set_editor_property('counter_offset',u.Vector(-7,0,4.2))
assert LEVEL.save_current_level();LEVEL.load_level('/Game/Persona/Maps/L_Hub')
print('CASINO016_SELECTIVE_IMPORT_OK',D['source_sha256'])
