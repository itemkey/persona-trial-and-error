
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];s=bpy.context.scene;o=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];cam=s.camera
right=Vector((cam.matrix_world[0][0],cam.matrix_world[1][0],0)).normalized();forward=Vector((-right.y,right.x,0))
if not o.get('framing_revision'):
    for v in o.data.vertices:v.co+=forward*.35
    o['framing_revision']='2.0m camera-forward distance; checked both source edits'
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
s.frame_set(223);s.render.filepath=str(ROOT/'Artifacts/FashionPlate/persona_item2.png');bpy.ops.render.render(write_still=True)
