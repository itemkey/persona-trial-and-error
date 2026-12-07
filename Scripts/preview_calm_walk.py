"""Temporary full-body animation diagnostic; no changes saved into the master."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk'
main=bpy.data.scenes['Fashion | City']
if '--video' in sys.argv:
    bpy.context.window.scene=main;main.frame_start=1;main.frame_end=72;main.render.resolution_percentage=50
    main.render.image_settings.media_type='VIDEO';main.render.image_settings.file_format='FFMPEG';main.render.ffmpeg.format='MPEG4';main.render.ffmpeg.codec='H264';main.render.ffmpeg.constant_rate_factor='HIGH';main.render.ffmpeg.ffmpeg_preset='GOOD';main.render.filepath=str(OUT/'calm_walk_city.mp4')
    bpy.ops.render.render(animation=True);print('CALM_CITY_VIDEO_DONE',flush=True)
elif '--final' in sys.argv:
    bpy.context.window.scene=main;main.frame_set(1);main.render.filepath=str(OUT/'calm_walk_city.png');bpy.ops.render.render(write_still=True)
else:
    qa=bpy.data.scenes.new('QA | Calm walk posture');bpy.context.window.scene=qa;qa.collection.children.link(bpy.data.collections['FH Angel A'])
    qa.render.engine='BLENDER_WORKBENCH';qa.render.resolution_x=720;qa.render.resolution_y=900;qa.render.resolution_percentage=100
    qa.display.shading.light='STUDIO';qa.display.shading.color_type='SINGLE';qa.display.shading.single_color=(.45,.45,.45);qa.display.shading.show_shadows=True;qa.display.shading.show_cavity=True;qa.display.shading.background_type='WORLD'
    qa.world=bpy.data.worlds.new('QA neutral');qa.world.color=(.12,.12,.12)
    data=bpy.data.cameras.new('QA camera');cam=bpy.data.objects.new('QA camera',data);qa.collection.objects.link(cam);qa.camera=cam;data.lens=60
    path=bpy.data.objects['FH Angel A | Path']
    for frame in [1,10,20]:
        qa.frame_set(frame);bpy.context.view_layer.update();origin=path.matrix_world.translation;forward=path.rotation_euler.to_matrix()@Vector((0,-1,0));right=path.rotation_euler.to_matrix()@Vector((1,0,0))
        cam.location=origin+forward*4+right*3+Vector((0,0,1.6));target=origin+Vector((0,0,.95));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        qa.render.filepath=str(OUT/('posture_%02d.png'%frame));bpy.ops.render.render(write_still=True)
    print('CALM_POSTURE_PREVIEW_DONE',flush=True)
