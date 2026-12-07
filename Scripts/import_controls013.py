"""Update only the changed poses, transit fixture and authored camera marker."""
import unreal as u,json,re,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_text(encoding='utf-8'));TOOLS=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary
for kind in ['Seated','Driving']:
    opt=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,import_mesh=False,import_as_skeletal=True,import_animations=True,import_materials=False,import_textures=False,skeleton=u.load_asset('/Game/Persona/Characters/SK_Persona_Skeleton')).items():opt.set_editor_property(k,v)
    opt.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True);opt.anim_sequence_import_data.set_editor_property('snap_to_closest_frame_boundary',True)
    t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/('A_'+kind+'.fbx'));t.destination_path='/Game/Persona/Heists/Animations';t.destination_name='A_'+kind;t.automated=True;t.replace_existing=True;t.save=True;t.options=opt;t.factory=u.FbxFactory();TOOLS.import_asset_tasks([t])
opt=u.FbxImportUI();opt.import_as_skeletal=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.automated_import_should_detect_type=False;opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013/SM_LiftTransit.fbx');t.destination_path='/Game/Persona/Casino/Meshes';t.destination_name='SM_LiftTransit';t.automated=True;t.replace_existing=True;t.save=False;t.options=opt;t.factory=u.FbxFactory();TOOLS.import_asset_tasks([t])
mesh=u.load_asset('/Game/Persona/Casino/Meshes/SM_LiftTransit')
for i,n in enumerate(D['meshes']['SM_LiftTransit']['materials']):mesh.set_material(i,u.load_asset('/Game/Persona/Casino/M_'+re.sub('[^A-Za-z0-9_]','_',n)))
if not L.save_loaded_asset(mesh,False):raise RuntimeError('Cannot save transit mesh')
car=u.load_asset('/Game/Persona/Heists/DA_HeistCar');markers=dict(car.get_editor_property('markers'));markers['Camera']=u.Vector(*D['vehicle_camera']);car.set_editor_property('markers',markers);L.save_loaded_asset(car,False)
t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013/SM_NPCChair.fbx');t.destination_path='/Game/Persona/Casino/Meshes';t.destination_name='SM_NPCChair';t.automated=True;t.replace_existing=True;t.save=False;t.options=opt;t.factory=u.FbxFactory();TOOLS.import_asset_tasks([t])
chair=u.load_asset('/Game/Persona/Casino/Meshes/SM_NPCChair')
for i,n in enumerate(D['meshes']['SM_NPCChair']['materials']):
    mat=u.load_asset('/Game/Persona/Progression/M_Location_'+re.sub('[^A-Za-z0-9_]','_',n)) or u.load_asset('/Game/Persona/Casino/M_'+re.sub('[^A-Za-z0-9_]','_',n))
    if mat:chair.set_material(i,mat)
L.save_loaded_asset(chair,False);assets=u.load_asset('/Game/Persona/Casino/DA_CasinoAssets');assets.set_editor_property('npc_chair',chair);L.save_loaded_asset(assets,False)
runpy.run_path(str(ROOT/'Scripts/update_catalog013.py'))
print('CONTROLS013_IMPORT_OK')
