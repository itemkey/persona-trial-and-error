"""Reflect actual guard inventory and generic NPC drops in resource searches."""
import unreal as u
L=u.EditorAssetLibrary
catalog=u.load_asset('/Game/Persona/Items/DA_ItemCatalog');items=[r for r in catalog.get_editor_property('items')]
weapons=[u.load_asset('/Game/Persona/Items/DA_Shotgun'),u.load_asset('/Game/Persona/Items/DA_Ammo12GA')]
for key in ['Shooting','Construction','Bank','TrainHeist']:
    trial=u.load_asset('/Game/Persona/Trials/DA_'+key)
    if not trial:continue
    finds=list(trial.get_editor_property('finds'));existing={str(f.get_editor_property('item')) for f in finds}
    for item in weapons+[i for i in items if i and i.get_editor_property('npc_drop_chance')>0]:
        if not item or str(item) in existing:continue
        f=u.PersonaTrialFind();f.set_editor_property('item',item);f.set_editor_property('source','Оружие и припасы охраны' if item in weapons else 'Возможная добыча NPC');f.set_editor_property('from_npc',True);finds.append(f);existing.add(str(item))
    trial.set_editor_property('finds',finds)
    if not L.save_loaded_asset(trial,False):raise RuntimeError('Cannot save catalog sources '+key)
print('CATALOG013_SOURCES_OK')
