"""Remove overlapping visible top corners of the two authored lift wells."""
import bpy,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
count=0;paint=0
for name in ['LOCATION | 05 Bank','LOCATION | 06 Train Heist']:
    for obj in bpy.data.collections[name].all_objects:
        # These are unit cubes; inactive location scenes have unevaluated bounds.
        if obj.name.startswith('Lift well') and obj.type=='MESH' and abs(obj.scale.x-.1)<.001 and abs(obj.scale.y-6.2)<.001:
            obj.scale.y=6.1;count+=1
        if obj.name.startswith('Parking end line') and obj.type=='MESH' and abs(obj.scale.y-2.2)<.001:
            obj.scale.y=2.12;paint+=1
assert count in [0,4],count
assert paint in [0,4],paint
assert bpy.context.window.scene.name=='Fashion | City'
runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('HEIST_WELL_CORNERS_FIXED',count,'PARKING_JOINS',paint)
