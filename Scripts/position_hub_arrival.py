"""Place the terminal at the near-right corner and author front arrival markers."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,math,runpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).resolve()==(PERSONA_MASTER).resolve()
bpy.context.window.scene=bpy.data.scenes['01 | HUB']
def enable(layer):
    layer.exclude=False
    for child in layer.children:enable(child)
enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
collection=bpy.data.collections['HUB.04 | Trial terminal'];pivot=bpy.data.objects['H01 · Trial terminal pivot']
destination=Vector((-4.45,4.0,0));delta=destination-pivot.location
for obj in collection.objects:
    if obj.get('lift_control')=='terminal':obj.location+=delta
pivot.location=destination
root=bpy.data.collections['LOCATION | 01 HUB'];markers=bpy.data.collections.get('HUB.05 | Player arrival')
if markers is None:markers=bpy.data.collections.new('HUB.05 | Player arrival');root.children.link(markers)
for index,x in enumerate([-1.8,-.6,.6,1.8]):
    name='H01 · Player arrival '+str(index);obj=bpy.data.objects.get(name)
    if obj is None:obj=bpy.data.objects.new(name,None);markers.objects.link(obj)
    obj.location=(x,10,.95);obj.rotation_euler.z=math.atan2(-10,-x);obj.empty_display_type='ARROWS';obj.empty_display_size=.4
    obj['persona_player_start']=index;obj['unreal_pitch']=-8.;obj['purpose']='Start in front of the lift, facing its platform and arrow controls.'
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('PERSONA_HUB_FRONT_ARRIVAL_AUTHORED')
