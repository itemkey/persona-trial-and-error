"""Read-only source verification, including evaluated workbench surfaces."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,runpy,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));report=ns['check']()
assert all(bpy.data.objects.get('Progression | Workbench '+n) for n in ['vice','top','base'])
assert bpy.data.objects.get('Casino | Dealer shotgun draw').animation_data.action
for n in ['M_BuildPreview','M_BuildInvalid']:assert bpy.data.materials[n]['unreal_package']=='/Game/Persona/Progression/'+n
scene=bpy.data.scenes.new('QA Workbench (unsaved)');scene.collection.children.link(bpy.data.collections['PROGRESSION | Workbench and money']);bpy.context.window.scene=scene;bpy.context.view_layer.update()
audit=runpy.run_path(str(ROOT/'Scripts/audit_blender_surfaces.py'))['audit'](scene,True)
report['workbench_surfaces']=audit;report['master_sha256']=hashlib.sha256((PERSONA_MASTER).read_bytes()).hexdigest()
out=ROOT/'.work/progression-master-verification.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'hierarchy':'passed','workbench_candidates':len(audit['candidates']),'source_sha256':report['master_sha256']}))
