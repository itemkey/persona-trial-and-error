"""Import only the saved 0.15 session kit; preserve the 0.14.1 car/map work."""
import unreal as u,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_text(encoding='utf-8'));A=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary;E=u.get_editor_subsystem(u.EditorActorSubsystem);LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def save(a):assert L.save_loaded_asset(a,False),a.get_path_name()
name='SM_CashTray';r=D['meshes'][name];opt=u.FbxImportUI();opt.import_as_skeletal=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.automated_import_should_detect_type=False;opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/(name+'.fbx'));t.destination_path='/Game/Persona/Casino/Meshes';t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=True;t.options=opt;t.factory=u.FbxFactory();A.import_asset_tasks([t]);mesh=u.load_asset(t.destination_path+'/'+name);assert mesh
# A reimport can retain the old one-slot material array. Build the complete
# array before assigning sections; set_material does not append missing slots.
materials=[]
for key in r['materials']:
    material=u.load_asset('/Game/Persona/Casino/M_'+re.sub('[^A-Za-z0-9_]','_',key));assert material,key
    materials.append(u.StaticMaterial(material_interface=material,material_slot_name=key))
mesh.set_editor_property('static_materials',materials)
for i in range(len(materials)):SM.set_lod_material_slot(mesh,i,0,i)
assert len(mesh.get_editor_property('static_materials'))==len(materials)
SM.remove_collisions(mesh);mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);save(mesh)
assets=u.load_asset('/Game/Persona/Casino/DA_CasinoAssets');animations=dict(assets.get_editor_property('animations'));skeleton=u.load_asset('/Game/Persona/Characters/SK_Persona_Skeleton')
for name in ['TableIdle','TablePeek']:
    options=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,import_mesh=False,import_as_skeletal=True,import_animations=True,import_materials=False,import_textures=False,skeleton=skeleton).items():options.set_editor_property(k,v)
    options.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True);options.anim_sequence_import_data.set_editor_property('snap_to_closest_frame_boundary',True)
    t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/('A_Casino_'+name+'.fbx'));t.destination_path='/Game/Persona/Casino/Animations';t.destination_name='A_Casino_'+name;t.automated=True;t.replace_existing=True;t.save=True;t.options=options;t.factory=u.FbxFactory();A.import_asset_tasks([t]);clip=u.load_asset(t.destination_path+'/'+t.destination_name);assert clip;animations[name]=clip
assets.set_editor_property('animations',animations)
sounds={}
for name in ['Card','Chips','Cloth']:
    t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/('S_Table_'+name+'.wav'));t.destination_path='/Game/Persona/Casino/Audio';t.destination_name='S_Table_'+name;t.automated=True;t.replace_existing=True;t.save=True;A.import_asset_tasks([t]);sound=u.load_asset(t.destination_path+'/'+t.destination_name);assert sound;sounds[name]=sound
assets.set_editor_property('sounds',sounds);save(assets)
LEVEL.load_level('/Game/Persona/Maps/L_Casino')
for a in E.get_all_level_actors():
    if a.get_class().get_name()=='PersonaCasinoTable':
        row=next(row for row in D['tables'] if row['index']==a.get_editor_property('table_index'));views=[]
        for v in row['views']:
            pitch,yaw,roll=v['rotation'];views.append(u.Transform(location=u.Vector(*v['position']),rotation=u.Rotator(pitch=pitch,yaw=yaw,roll=roll),scale=u.Vector(1,1,1)))
        a.set_editor_property('camera_views',views);a.set_editor_property('rest_hands',[u.Vector(*v) for v in row['rest_hands']])
    if a.get_class().get_name()=='PersonaCasinoCashier':a.set_editor_property('customer_offset',u.Vector(75,0,-18))
assert LEVEL.save_current_level()
LEVEL.load_level('/Game/Persona/Maps/L_Hub');print('CASINO015_SESSION_IMPORTED')
