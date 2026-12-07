"""Import only the verified master-authored roulette prop; leave maps untouched."""
import unreal as u,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_text(encoding='utf-8'));T=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary;M=u.MaterialEditingLibrary
name='SM_RouletteLayout';r=D['meshes'][name];mats=[]
for key in r['materials']:
    record=D['materials'][key];n='M_'+re.sub('[^A-Za-z0-9_]','_',key);p='/Game/Persona/Casino/'+n;a=u.load_asset(p) or T.create_asset(n,'/Game/Persona/Casino',u.Material,u.MaterialFactoryNew());M.delete_all_material_expressions(a)
    c=M.create_material_expression(a,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*record['color'][:3],1));M.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=M.create_material_expression(a,u.MaterialExpressionConstant);rough.set_editor_property('r',record.get('roughness',.9));M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS);a.set_editor_property('two_sided',True);M.recompile_material(a);assert L.save_loaded_asset(a,False);mats.append(a)
options=u.FbxImportUI();options.import_as_skeletal=False;options.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;options.automated_import_should_detect_type=False;options.import_materials=False;options.import_textures=False
opt=options.static_mesh_import_data;opt.combine_meshes=True;opt.auto_generate_collision=False;opt.convert_scene=True;opt.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Casino013'/(name+'.fbx'));task.destination_path='/Game/Persona/Casino/Meshes';task.destination_name=name;task.automated=True;task.replace_existing=True;task.save=True;task.options=options;task.factory=u.FbxFactory();T.import_asset_tasks([task])
mesh=u.load_asset('/Game/Persona/Casino/Meshes/'+name);assert mesh
sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
# Reimport can retain the old SectionInfoMap even when FBX slots are correct.
# This prop has one section for each of its five source material slots.
for i,m in enumerate(mats):mesh.set_material(i,m);sm.set_lod_material_slot(mesh,i,0,i)
assert [sm.get_lod_material_slot(mesh,0,i) for i in range(len(mats))]==list(range(len(mats)))
sm.remove_collisions(mesh);mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);assert L.save_loaded_asset(mesh,False)
print('ROULETTE014_IMPORT_OK')
