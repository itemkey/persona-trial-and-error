"""Local physics/navigation integration edits, without reimporting unchanged art."""
import unreal as u
L=u.EditorAssetLibrary;LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);ACTORS=u.get_editor_subsystem(u.EditorActorSubsystem)
mesh=u.load_asset('/Game/Persona/Heists/DA_HeistCar').get_editor_property('body');physics=mesh.get_editor_property('physics_asset');u.PersonaAssetTools.configure_car_physics(physics,mesh);L.save_loaded_asset(physics,False);L.save_loaded_asset(mesh,False)
for key,pos,scale in [('Bank',[14200,-13000,-12600],[25,22,6]),('TrainHeist',[31500,-46000,-12400],[100,32,7])]:
 LEVEL.load_level('/Game/Persona/Maps/L_'+key)
 for a in ACTORS.get_all_level_actors():
  if isinstance(a,u.NavMeshBoundsVolume):a.set_actor_location(u.Vector(*pos),False,False);a.set_actor_scale3d(u.Vector(*scale))
 u.PersonaAssetTools.build_navigation(u.EditorLevelLibrary.get_editor_world());LEVEL.save_current_level()
casino=u.load_asset('/Game/Persona/Trials/DA_Casino');casino.set_editor_property('loot_description','Победите дилера в пяти играх. Для ставок нужны купюры: их можно добыть в ограблении банка. Деталь верстака необходимо вывезти в хаб.');L.save_loaded_asset(casino,False)
print('HEIST_RUNTIME_ASSETS_PATCHED')
