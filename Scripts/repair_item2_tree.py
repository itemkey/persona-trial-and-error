
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
o=bpy.data.objects.get('Empty.003');s=bpy.data.scenes['Fashion | City'];root=bpy.data.collections['LOCATION | Fashion City']
if o and o.name not in bpy.data.scenes['00 | PERSONA'].objects:
    print('Link new empty into shared location hierarchy',o.name,[c.name for c in o.users_collection],flush=True)
    tech=bpy.data.collections.get('FH | Техническое')
    if tech is None:
        tech=bpy.data.collections.new('FH | Техническое');root.children.link(tech)
    tech.objects.link(o)
    if o.name in s.collection.objects:s.collection.objects.unlink(o)
hierarchy.configure_outliners();hierarchy.configure_stock_interaction()
bpy.context.window.scene=s
print(hierarchy.check(),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
