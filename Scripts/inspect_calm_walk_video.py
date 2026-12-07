import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk'
s=bpy.data.scenes.new('QA | Encoded calm walk');bpy.context.window.scene=s
s.sequence_editor_create().strips.new_movie('Calm walking',str(OUT/'calm_walk_city.mp4'),channel=1,frame_start=1)
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.use_sequencer=True;s.render.use_compositing=False
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.image_settings.file_format='PNG'
for frame in [8,26,48]:
    s.frame_set(frame);s.render.filepath=str(OUT/('video_frame_%02d.png'%frame));bpy.ops.render.render(write_still=True)
print('ENCODED_CALM_VIDEO_INSPECTED',flush=True)
