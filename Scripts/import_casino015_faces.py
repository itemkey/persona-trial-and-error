"""Import saved 52 readable faces and hide only the source-retired felt words."""
import unreal as u,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_text(encoding='utf-8'));A=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary;E=u.get_editor_subsystem(u.EditorActorSubsystem);LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert SM,'Use -ExecutePythonScript in the full editor, not a commandlet'
checks=[]
for card in range(52):
    name='SM_Card_%02d'%card;r=D['meshes'][name];opt=u.FbxImportUI();opt.import_as_skeletal=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.automated_import_should_detect_type=False;opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True;opt.static_mesh_import_data.auto_generate_collision=False
    t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/(name+'.fbx'));t.destination_path='/Game/Persona/Casino/Meshes';t.destination_name=name;t.automated=True;t.replace_existing=True;t.save=True;t.options=opt;t.factory=u.FbxFactory();A.import_asset_tasks([t]);mesh=u.load_asset(t.destination_path+'/'+name);assert mesh
    materials=[]
    for key in r['materials']:
        mat=u.load_asset('/Game/Persona/Casino/M_'+re.sub('[^A-Za-z0-9_]','_',key));assert mat;materials.append(u.StaticMaterial(material_interface=mat,material_slot_name=key))
    mesh.set_editor_property('static_materials',materials)
    for i in range(len(materials)):SM.set_lod_material_slot(mesh,i,0,i)
    SM.remove_collisions(mesh);mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);assert L.save_loaded_asset(mesh,False);checks.append(name)
LEVEL.load_level('/Game/Persona/Maps/L_Casino');hidden=[]
for actor in E.get_all_level_actors():
    if not isinstance(actor,u.StaticMeshActor):continue
    comp=actor.static_mesh_component;mesh=comp.get_editor_property('static_mesh')
    if mesh and mesh.get_name() in D['hide_table_label_meshes']:
        bounds=mesh.get_bounds();assert bounds.box_extent.z<.1,(mesh.get_name(),bounds.box_extent)
        assert len(mesh.get_editor_property('static_materials'))==1
        actor.modify();comp.modify();actor.set_actor_hidden_in_game(True);comp.set_visibility(False);comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);hidden.append(mesh.get_name())
assert set(hidden)==set(D['hide_table_label_meshes']),hidden
assert LEVEL.save_current_level();LEVEL.load_level('/Game/Persona/Maps/L_Hub')
(ROOT/'Artifacts/Casino015/face-import.json').write_text(json.dumps(dict(meshes=checks,retired_labels=hidden,source_sha256=D['source_sha256']),indent=2),encoding='utf-8');print('CASINO015_READABLE_FACES_IMPORTED',len(checks))
