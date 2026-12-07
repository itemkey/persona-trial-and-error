"""Import only assets exported from the saved PERSONA master."""
import unreal as u,json,re,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=json.loads((ROOT/'SourceArt/Heists/manifest.json').read_text(encoding='utf8'))
BASE='/Game/Persona';DEST=BASE+'/Heists';L=u.EditorAssetLibrary;T=u.AssetToolsHelpers.get_asset_tools();M=u.MaterialEditingLibrary
LEVEL=u.get_editor_subsystem(u.LevelEditorSubsystem);ACTORS=u.get_editor_subsystem(u.EditorActorSubsystem);SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
u.SystemLibrary.execute_console_command(u.EditorLevelLibrary.get_editor_world(),'Interchange.FeatureFlags.Import.FBX 0')
def cls(n):return u.load_class(None,'/Script/PersonaTrial.'+n)
def save(a):
 if not L.save_loaded_asset(a,only_if_is_dirty=False):raise RuntimeError('Cannot save '+a.get_path_name())
def asset(n,path,typ,factory):return u.load_asset(path+'/'+n) or T.create_asset(n,path,typ,factory)
def data(n,typ):
 f=u.DataAssetFactory();f.set_editor_property('data_asset_class',cls(typ));return asset(n,DEST,cls(typ),f)
materials={}
vehicle_only = '-PersonaVehicleOnly' in u.SystemLibrary.get_command_line()
vehicle_meshes = {D['vehicle'].get('body','SK_HeistCar'), *[part['mesh'] for part in D['vehicle']['parts']]}
vehicle_materials = {m for name in vehicle_meshes for m in D['meshes'][name]['materials']}
for n,r in D['materials'].items():
 if vehicle_only and n not in vehicle_materials:continue
 existing=u.load_asset(DEST+'/Materials/M_'+re.sub('[^A-Za-z0-9_]','_',n))
 # The hub has directional lighting. Preserve a little of the surface tone on its shadow side.
 ink=.12 if 'metal' in r and r.get('opacity',1)==1 else .035
 emission=max(ink,r['emission'])
 if existing:
  if n.startswith('Sedan_'):
   mult=M.get_material_property_input_node(existing,u.MaterialProperty.MP_EMISSIVE_COLOR)
   factor=next(v for v in M.get_inputs_for_material_expression(existing,mult) if isinstance(v,u.MaterialExpressionConstant))
   if abs(factor.get_editor_property('r')-emission)>1e-5:
    factor.set_editor_property('r',emission);M.recompile_material(existing);save(existing)
  materials[n]=existing
  continue
 name='M_'+re.sub('[^A-Za-z0-9_]','_',n);a=asset(name,DEST+'/Materials',u.Material,u.MaterialFactoryNew());M.delete_all_material_expressions(a)
 c=M.create_material_expression(a,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*r['color'][:3],1));M.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
 properties=[(u.MaterialProperty.MP_ROUGHNESS,r.get('roughness',1)),(u.MaterialProperty.MP_SPECULAR,.45 if 'metal' in r else 0)]
 if 'metal' in r: properties.append((u.MaterialProperty.MP_METALLIC,r['metal']))
 if r.get('opacity',1)<1:
  a.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
  a.set_editor_property('two_sided',True)
  a.set_editor_property('translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
  properties.append((u.MaterialProperty.MP_OPACITY,r['opacity']))
 for prop,value in properties:
  v=M.create_material_expression(a,u.MaterialExpressionConstant);v.set_editor_property('r',value);M.connect_material_property(v,'',prop)
 mult=M.create_material_expression(a,u.MaterialExpressionMultiply);e=M.create_material_expression(a,u.MaterialExpressionConstant);e.set_editor_property('r',emission);M.connect_material_expressions(c,'',mult,'A');M.connect_material_expressions(e,'',mult,'B');M.connect_material_property(mult,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
 M.set_material_usage(a,u.MaterialUsage.MATUSAGE_SKELETAL_MESH);M.recompile_material(a);save(a);materials[n]=a
meshes={}
for name,r in D['meshes'].items():
 if vehicle_only and name not in vehicle_meshes:continue
 if r['skeletal']:
  old=u.load_asset(DEST+'/Meshes/'+name)
  if old and not old.get_editor_property('skeleton'):L.delete_loaded_asset(old)
 opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.import_materials=False;opt.import_textures=False;opt.import_animations=False;opt.import_as_skeletal=r['skeletal'];opt.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH if r['skeletal'] else u.FBXImportType.FBXIT_STATIC_MESH
 md=opt.skeletal_mesh_import_data if r['skeletal'] else opt.static_mesh_import_data;md.convert_scene=True;md.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
 if r['skeletal']:opt.create_physics_asset=True;md.set_editor_property('import_morph_targets',False)
 else:md.combine_meshes=True;md.auto_generate_collision=False
 task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Heists'/(name+'.fbx'));task.destination_path=DEST+'/Meshes';task.destination_name=name;task.automated=True;task.replace_existing=True;task.save=True;task.options=opt;task.factory=u.FbxFactory();T.import_asset_tasks([task]);a=u.load_asset(DEST+'/Meshes/'+name)
 if not a:raise RuntimeError('Import failed '+name)
 if name.startswith(('SK_Sedan','SM_Sedan_')):
  source_names={n.replace(' ','_'):n for n in r['materials']}
  slots=list(a.get_editor_property('materials' if r['skeletal'] else 'static_materials'))
  for slot in slots:
   label=str(slot.get_editor_property('imported_material_slot_name'))
   slot.set_editor_property('material_interface',materials[source_names[label]])
  a.set_editor_property('materials' if r['skeletal'] else 'static_materials',slots)
 elif r['skeletal']:
  slots=list(a.get_editor_property('materials'))
  for slot,n in zip(slots,r['materials']):slot.set_editor_property('material_interface',materials[n])
  a.set_editor_property('materials',slots)
 else:
  for i,n in enumerate(r['materials']):a.set_material(i,materials[n])
 if r['skeletal']:
  physics=a.get_editor_property('physics_asset') or asset('PA_HeistCar',DEST+'/Meshes',u.PhysicsAsset,u.PhysicsAssetFactory())
  u.PersonaAssetTools.configure_car_physics(physics,a);save(physics);save(a.get_editor_property('skeleton'))
 else:
  # Sedan components are query-only, with auto-generated simple collision disabled.
  # Python commandlets can import them without the graphical static mesh editor.
  if SM:SM.remove_collisions(a)
  elif not vehicle_only:raise RuntimeError('Full heist import needs the static mesh editor subsystem')
  body=a.get_editor_property('body_setup')
  if name=='SM_Dynamite':SM.add_simple_collisions(a,u.ScriptingCollisionShapeType.BOX);body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_DEFAULT)
  else:body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 if name=='SM_Dynamite':
  extent=a.get_bounds().box_extent
  assert all(abs(a-b)<.1 for a,b in zip(sorted([extent.x,extent.y,extent.z]),[3.5,7.5,11.5])),extent
 save(a);meshes[name]=a
car=data('DA_HeistCar','PersonaVehicleDefinition');car.set_editor_property('body',meshes[D['vehicle'].get('body','SK_HeistCar')]);parts=[]
for r in D['vehicle']['parts']:
 p=u.PersonaVehiclePart();p.set_editor_property('name',r['name']);p.set_editor_property('mesh',meshes[r['mesh']]);p.set_editor_property('offset',u.Vector(*r['position']));parts.append(p)
car.set_editor_property('parts',parts);car.set_editor_property('markers',{k:u.Vector(*v) for k,v in D['vehicle']['markers'].items()});save(car)

def import_occupants():
 skeleton=u.load_asset(BASE+'/Characters/SK_Persona_Skeleton')
 if not skeleton:
  for a in u.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(u.TopLevelAssetPath('/Script/Engine','Skeleton'),True):
   if a.asset_name=='SK_Persona_Skeleton':skeleton=a.get_asset();break
 if not skeleton:raise RuntimeError('PERSONA skeleton unavailable')
 for kind in (['SedanPassenger'] if vehicle_only else ['Seated','Driving','SedanPassenger']):
  opt=u.FbxImportUI()
  for k,v in dict(automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,import_mesh=False,import_as_skeletal=True,import_animations=True,import_materials=False,import_textures=False,skeleton=skeleton).items():opt.set_editor_property(k,v)
  opt.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True)
  opt.anim_sequence_import_data.set_editor_property('snap_to_closest_frame_boundary',True)
  task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Heists'/('A_'+kind+'.fbx'));task.destination_path=DEST+'/Animations';task.destination_name='A_'+kind;task.automated=True;task.replace_existing=True;task.save=True;task.options=opt;task.factory=u.FbxFactory();T.import_asset_tasks([task])
  if not task.imported_object_paths or not u.load_asset(DEST+'/Animations/A_'+kind):raise RuntimeError('Missing occupant animation '+kind)
import_occupants()

if vehicle_only:
 print('PERSONA_SEDAN_IMPORT_OK',len(parts))
else:
 old_ambient=u.load_asset(DEST+'/T_HeistAmbient')
 if old_ambient and not isinstance(old_ambient,u.TextureCube):L.delete_loaded_asset(old_ambient)
 u.SystemLibrary.execute_console_command(u.EditorLevelLibrary.get_editor_world(),'Interchange.FeatureFlags.Import.HDR 0')
 task=u.AssetImportTask();task.filename=str(ROOT/'SourceArt/Heists/T_HeistAmbient.hdr');task.destination_path=DEST;task.destination_name='T_HeistAmbient';task.automated=True;task.replace_existing=True;task.save=True;task.factory=u.TextureFactory();T.import_asset_tasks([task]);ambient=u.load_asset(DEST+'/T_HeistAmbient')
 if not isinstance(ambient,u.TextureCube):raise RuntimeError('Neutral HDR must import as a cubemap')
 item=data('DA_Dynamite','PersonaItemDefinition');item.set_editor_property('display_name','Динамит');item.set_editor_property('dynamite',True);item.set_editor_property('max_stack',4);item.set_editor_property('mesh',meshes['SM_Dynamite']);item.set_editor_property('carry_offset',u.Vector(65,0,-28));save(item)
 catalog=u.load_asset(BASE+'/Items/DA_ItemCatalog');items=list(catalog.get_editor_property('items'))
 if item not in items:items.append(item);catalog.set_editor_property('items',items);save(catalog)
 def spawn(typ,label,pos):
  a=ACTORS.spawn_actor_from_class(typ,u.Vector(*pos));a.set_actor_label(label);a.set_editor_property('tags',['PersonaHeist']);return a
 for key,r in D['maps'].items():
  path=BASE+'/Maps/L_'+key
  if L.does_asset_exist(path):
   LEVEL.load_level(path)
   for a in ACTORS.get_all_level_actors():
    if not isinstance(a,(u.WorldSettings,u.LevelScriptActor,u.Brush)):ACTORS.destroy_actor(a)
  else:LEVEL.new_level(path)
  W=u.EditorLevelLibrary.get_editor_world();W.get_world_settings().set_editor_property('default_game_mode',cls('PersonaGameMode'));offset=[0,0,-12600]
  for name in r['meshes']:
   a=spawn(u.StaticMeshActor,name,offset);a.static_mesh_component.set_static_mesh(meshes[name]);a.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
  train_actor=None
  for marker in r['markers']:
   pos=[x+y for x,y in zip(marker['position'],offset)];a=spawn(cls('PersonaHeistPoint'),marker['role']+' '+str(marker['index']),pos);a.set_editor_property('point_role',marker['role']);a.set_editor_property('scenario',key);a.set_editor_property('index',marker['index'])
   if marker.get('mesh'):a.get_editor_property('mesh').set_static_mesh(meshes[marker['mesh']])
   if marker.get('lid'):
    a.get_editor_property('lid').set_static_mesh(meshes[marker['lid']]);a.get_editor_property('lid').set_relative_location(u.Vector(-67,0,71),False,False);a.set_editor_property('train_local',u.Vector(*marker['train_local']))
   if marker['role']=='TrainRoot':a.get_editor_property('mesh').set_mobility(u.ComponentMobility.MOVABLE);train_actor=a
  for i,light in enumerate(r['lights']):
   a=spawn(u.PointLight,'Light '+str(i),[x+y for x,y in zip(light['position'],offset)]);c=a.point_light_component;c.set_mobility(u.ComponentMobility.MOVABLE);c.set_editor_property('intensity',max(5000,min(300000,light['energy']*35)));c.set_editor_property('attenuation_radius',light.get('radius',3000));c.set_editor_property('cast_shadows',True)
   if light.get('moving') and train_actor:a.attach_to_actor(train_actor,'',u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,u.AttachmentRule.KEEP_WORLD,False)
  sun=spawn(u.DirectionalLight,'Sky light',[0,0,offset[2]+10000]);sun.set_actor_rotation(u.Rotator(pitch=-45,yaw=20,roll=0),False);sunlight=sun.get_component_by_class(u.DirectionalLightComponent);sunlight.set_mobility(u.ComponentMobility.MOVABLE);sunlight.set_editor_property('intensity',2.)
  sky=spawn(u.SkyLight,'Ambient sky',[0,0,offset[2]+2000]);skylight=sky.get_component_by_class(u.SkyLightComponent);skylight.set_mobility(u.ComponentMobility.MOVABLE);skylight.set_editor_property('source_type',u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP);skylight.set_editor_property('cubemap',ambient);skylight.set_editor_property('intensity',.7)
  nav=spawn(u.NavMeshBoundsVolume,'Heist navigation',[14200,-13000,-12600] if key=='Bank' else [31500,-46000,-12400]);nav.set_actor_scale3d(u.Vector(25,22,6) if key=='Bank' else u.Vector(100,32,7));u.PersonaAssetTools.build_navigation(W)
  if not LEVEL.save_current_level():raise RuntimeError('Cannot save '+path)
  f=u.DataAssetFactory();f.set_editor_property('data_asset_class',cls('PersonaTrialDefinition'));trial=asset('DA_'+key,BASE+'/Trials',cls('PersonaTrialDefinition'),f);trial.set_editor_property('trial_id',key);trial.set_editor_property('scenario',key);trial.set_editor_property('available',True);trial.set_editor_property('arrival',u.Vector(*offset));trial.set_editor_property('map',u.load_asset(path));trial.set_editor_property('display_name','Ограбление банка' if key=='Bank' else 'Ограбление поезда')
  trial.set_editor_property('loot_description','Посетите банк без оружия для разведки. При нападении угрожайте сотруднику или взорвите хранилище динамитом. Вывезите деньги до оцепления. Машина у лифта; ручное сцепление и передачи.' if key=='Bank' else 'Вскройте машину за 60 с, заведите её и доезжайте до переезда за 180 с. Перекройте путь составу, нейтрализуйте машиниста и найдите динамит в одном из 50 ящиков. Полиция не перекрывает эвакуацию.')
  find=u.PersonaTrialFind();find.set_editor_property('item',u.load_asset(BASE+'/Progression/DA_Banknote') if key=='Bank' else item);find.set_editor_property('source','Хранилище — 20 пачек по 100 купюр' if key=='Bank' else 'Один из 50 ящиков в поезде');trial.set_editor_property('finds',[find]);save(trial)
 if '-ProgressionHubOnly' in u.SystemLibrary.get_command_line():runpy.run_path(str(ROOT/'Scripts/import_progression.py'))
 LEVEL.load_level(BASE+'/Maps/L_Hub')
 if not any(a.get_class()==cls('PersonaHeistDirector') for a in ACTORS.get_all_level_actors()):spawn(cls('PersonaHeistDirector'),'Heist director',[0,0,0])
 if not LEVEL.save_current_level():raise RuntimeError('Cannot save hub')
 print('PERSONA_HEIST_IMPORT_OK')
