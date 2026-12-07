"""Canonical art source. Runtime exports stay in the Unreal repository."""
from pathlib import Path
import os

REPO = Path(__file__).resolve().parents[1]
BLENDER_PROJECT = Path(r'E:/creativity/persona/blender_project')
MASTER = BLENDER_PROJECT / 'persona_01.blend'
HIERARCHY = BLENDER_PROJECT / 'Scripts/organize_blender_hierarchy.py'


def require_master():
    import bpy
    if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != MASTER.resolve():
        raise RuntimeError(f'Open the canonical PERSONA master first: {MASTER}')
    return MASTER


def check_master():
    import runpy
    require_master()
    return runpy.run_path(str(HIERARCHY))['check']()


def organize_master():
    import runpy
    require_master()
    module = runpy.run_path(str(HIERARCHY))
    module['organize']()
    return module['check']()
