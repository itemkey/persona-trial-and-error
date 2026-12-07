import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'Scripts'))
import bpy
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if not s.get('casino014_clear_side_aisle'):
 for o in bpy.data.collections['LOCATION | 03 Casino'].all_objects:
  if 'AUDIT' in o.name:o['source_only']=True;o.hide_render=True
 s['casino014_clear_side_aisle']=True;organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASINO014_SIDE_AISLES_CLEAR')
