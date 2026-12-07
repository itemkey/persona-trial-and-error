"""Replace skin weights only, keeping the live skeleton, physics and materials."""
import unreal as u
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];TOOLS=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary
for name in ['SK_Persona','SK_Persona_Arms']:
    old=u.load_asset('/Game/Persona/Characters/'+name);skeleton=old.get_editor_property('skeleton');physics=old.get_editor_property('physics_asset');materials=[m.material_interface for m in old.get_editor_property('materials')]
    options=u.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,import_mesh=True,import_as_skeletal=True,import_animations=False,import_materials=False,import_textures=False,create_physics_asset=False,skeleton=skeleton,physics_asset=physics).items():options.set_editor_property(k,v)
    data=options.skeletal_mesh_import_data;data.set_editor_property('import_morph_targets',True);data.set_editor_property('update_skeleton_reference_pose',False);data.set_editor_property('use_t0_as_ref_pose',False);data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Skin013'/(name+'.fbx'));task.destination_path='/Game/Persona/Characters';task.destination_name=name;task.automated=True;task.replace_existing=True;task.save=False;task.options=options;task.factory=u.FbxFactory();TOOLS.import_asset_tasks([task])
    mesh=u.load_asset('/Game/Persona/Characters/'+name);mesh.set_editor_property('physics_asset',physics)
    slots=list(mesh.get_editor_property('materials'))
    for i,slot in enumerate(slots):slot.material_interface=materials[min(i,len(materials)-1)]
    mesh.set_editor_property('materials',slots)
    if not L.save_loaded_asset(mesh,False):raise RuntimeError('Cannot save clean skin '+name)
print('PERSONA_CLEAN_SKIN_IMPORT_OK')
