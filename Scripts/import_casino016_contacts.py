"""Import only already-saved chair hand contacts."""
import json,unreal as u
from pathlib import Path
data=json.loads((Path(__file__).resolve().parents[1]/'SourceArt/Casino013/manifest.json').read_bytes());level=u.get_editor_subsystem(u.LevelEditorSubsystem);actors=u.get_editor_subsystem(u.EditorActorSubsystem)
level.load_level('/Game/Persona/Maps/L_Casino')
for a in actors.get_all_level_actors():
    if a.get_class().get_name()=='PersonaCasinoTable':
        row=next(row for row in data['tables'] if row['index']==a.get_editor_property('table_index'));a.set_editor_property('rest_hands',[u.Vector(*v) for v in row['rest_hands']])
assert level.save_current_level();level.load_level('/Game/Persona/Maps/L_Hub');print('CASINO016_CONTACTS_IMPORT_OK')
