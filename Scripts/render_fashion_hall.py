"""Read-only background renders of the saved clothing scene."""
import argparse
import sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
CITY='Fashion | City' in bpy.data.scenes
OUT=ROOT/('Artifacts/FashionCity' if CITY else 'Artifacts/FashionHall')
TAG='fashion_city' if CITY else 'fashion_hall'
p=argparse.ArgumentParser()
p.add_argument('--mode',choices=['draft','still','motion','gait','gait_motion'],default='draft')
p.add_argument('--frame',type=int,default=1)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.data.scenes['Fashion | City' if CITY else 'Fashion | Hall'];bpy.context.window.scene=s
s.frame_set(args.frame)
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.resolution_percentage=100
if args.mode=='still':
    s.render.resolution_x=1920;s.render.resolution_y=1080
    s.eevee.taa_render_samples=96
    s.render.filepath=str(OUT/f'{TAG}_{args.frame:04d}.png')
else:
    s.render.resolution_x=960;s.render.resolution_y=540
    s.eevee.taa_render_samples=24
    s.eevee.volumetric_samples=24
    s.render.filepath=str(OUT/f'{args.mode}_{args.frame:04d}.png')
if args.mode in ['gait','gait_motion']:
    # Diagnostic camera only, never saved back into the project.
    root=bpy.data.objects['FH Angel A | Path']
    pos=root.matrix_world.translation
    data=bpy.data.cameras.new('Temporary gait camera')
    cam=bpy.data.objects.new('Temporary gait camera',data)
    s.collection.objects.link(cam)
    pivot=bpy.data.objects.new('Temporary gait camera pivot',None);s.collection.objects.link(pivot)
    constraint=pivot.constraints.new('COPY_LOCATION');constraint.target=root
    cam.parent=pivot
    cam.location=root.rotation_euler.to_matrix()@Vector((4,-1,1.05))
    cam.rotation_euler=(Vector((0,0,.9))-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=4.0
    s.camera=cam
    for obj in s.objects:
        if obj.type in ['MESH','CURVE','FONT','LIGHT'] and not obj.name.startswith('FH Angel A |') and obj.name!='FH | Continuous floor':obj.hide_render=True
    import sys
    sys.path.insert(0,str(ROOT/'Scripts'))
    from author_fashion_hall import area,material
    m=material('Temporary gait floor',(.18,.18,.18),1)
    floor=bpy.data.objects['FH | Continuous floor'];floor.data=floor.data.copy();floor.data.materials.clear();floor.data.materials.append(m)
    area('Temporary gait key',pos+Vector((2,-4,5)),pos+Vector((0,0,1)),900,5,5,s.collection)
    s.render.use_compositing=False
    s.world=s.world.copy()
    s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.6,.6,.6,1)
    s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0
    s.frame_end=150
if args.mode in ['motion','gait_motion']:
    s.render.resolution_x=768;s.render.resolution_y=432
    s.eevee.taa_render_samples=16
    s.eevee.volumetric_samples=16
    s.eevee.shadow_ray_count=1
    s.render.image_settings.media_type='VIDEO'
    s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
    s.render.ffmpeg.constant_rate_factor='MEDIUM'
    s.render.ffmpeg.ffmpeg_preset='GOOD'
    s.render.filepath=str(OUT/(TAG+'_gait.mp4' if args.mode=='gait_motion' else TAG+'_20s.mp4'))
    bpy.ops.render.render(animation=True,scene=s.name)
else:
    bpy.ops.render.render(write_still=True,scene=s.name)
print('FASHION_RENDER_OK '+s.render.filepath,flush=True)
