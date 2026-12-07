"""Import only the independently authored duel clips and saved source timings."""
import unreal as u,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Casino013/manifest.json').read_bytes())
T=u.AssetToolsHelpers.get_asset_tools();L=u.EditorAssetLibrary;assets=u.load_asset('/Game/Persona/Casino/DA_CasinoAssets');animations=dict(assets.get_editor_property('animations'));skeleton=u.load_asset('/Game/Persona/Characters/SK_Persona_Skeleton')
for who in ['Player','Dealer']:
    for action in ['Pickup','Aim','Fire','Return']:
        name=who+'Duel'+action;t=u.AssetImportTask();t.filename=str(ROOT/'SourceArt/Casino013'/('A_Casino_'+name+'.fbx'));t.destination_path='/Game/Persona/Casino/Animations';t.destination_name='A_Casino_'+name;t.automated=True;t.replace_existing=True;t.save=True
        o=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,import_mesh=False,import_as_skeletal=True,import_animations=True,import_materials=False,import_textures=False,skeleton=skeleton).items():o.set_editor_property(k,v)
        o.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True);o.anim_sequence_import_data.set_editor_property('snap_to_closest_frame_boundary',True);t.options=o;t.factory=u.FbxFactory();T.import_asset_tasks([t]);clip=u.load_asset(t.destination_path+'/'+t.destination_name);assert clip,name;animations[name]=clip
assets.set_editor_property('animations',animations)
for k,v in D['casino017_timings'].items():assets.set_editor_property(k,v)
assets.set_editor_property('duel_gun_grip',u.Vector(0,4.5,2.5));assets.set_editor_property('duel_gun_muzzle',u.Vector(0,-15.5,7.3))
assert L.save_loaded_asset(assets,False);print('CASINO017_SELECTED_IMPORT_OK',D['source_sha256'])
