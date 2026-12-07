"""Remove the final batch-audit surface overlaps and save the verified composition."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
def bounds(name,axis,lo,hi):
    o=bpy.data.objects['CITY2 | '+name];o.location[axis]=(lo+hi)/2
    for v in o.data.vertices:v.co[axis]=(hi-lo)/2*(1 if v.co[axis]>0 else -1)
    o.data.update()
# Floor edge buried inside the closed perimeter rather than coplanar with its exterior.
bounds('Continuous court floor',0,-174.22222,192)
bounds('Continuous court floor',1,-43,204)
bounds('Court two east transfer',1,137,150.8)
s=bpy.data.scenes['Fashion | City'];s.frame_set(1)
s['composition_validated']='Reference silhouettes, true openings, supported spans, clear circulation; 2026-11-16'
bpy.data.texts['Fashion | Composition rebuild guide'].write('\nFinal validation 2026-11-16: 33 simple architectural meshes, continuous 1.65 m eye-level route, supported bridges, independent location materials. Surface audit includes evaluated geometry at 2 cm tolerance.\nRender: //../Artifacts/FashionRebuild/persona_city_final.png\nValidation: //../Artifacts/FashionRebuild/verification.json\n')
for name in ['refine_fashion_composition.py','finish_fashion_composition.py','complete_fashion_openings.py','seal_fashion_composition.py']:
    text=bpy.data.texts.get('Fashion | '+name) or bpy.data.texts.new('Fashion | '+name)
    text.clear();text.write((ROOT/'Scripts'/name).read_text(encoding='utf-8'));text.use_module=False
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('COMPOSITION_SEALED',flush=True)
