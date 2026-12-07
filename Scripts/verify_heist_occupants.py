"""Read-only review of the master-authored driving pose inside the source car."""
import bpy,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];s=bpy.data.scenes['Library | Heist occupants'];bpy.context.window.scene=s
car=bpy.data.collections['VEHICLE | Heist sedan'];s.collection.children.link(car)
def enable(l):
 l.exclude=False
 for child in l.children:enable(child)
enable(bpy.context.view_layer.layer_collection)
rig=bpy.data.objects['Heist Occupant Rig'];rig.animation_data.action=bpy.data.actions['Heist Driving'];rig.location=(.4,.4,0);rig.rotation_euler.z=math.pi/2;s.frame_set(1);bpy.context.view_layer.update()
assert abs(rig.pose.bones['pelvis'].head.z-.47)<.02
camera=bpy.data.objects['Car overview'];s.camera=camera;camera.location=(3.4,2.5,1.8);camera.rotation_euler=(Vector((.1,.25,.85))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.lens=28
s.world=bpy.data.scenes['Library | Heist sedan'].world;s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.filepath=str(ROOT/'.work/HeistQA/driver_pose.png');bpy.ops.render.render(write_still=True)
print('HEIST_OCCUPANT_SOURCE_CHECKED')
