"""Preserve original camera transform components without matrix decomposition rounding."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
source=bpy.data.objects['HUB.01 | Room'];s=bpy.data.scenes['Fashion | City'];camera=s.camera
assert source.parent is None and camera.parent is None
camera.rotation_mode=source.rotation_mode
for prop in ['location','rotation_euler','rotation_quaternion','rotation_axis_angle','scale','delta_location','delta_rotation_euler','delta_rotation_quaternion','delta_scale']:
    setattr(camera,prop,getattr(source,prop)[:])
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
