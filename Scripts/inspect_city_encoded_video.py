"""Read-only decode of the final movie through Blender's sequencer."""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2'
s=bpy.data.scenes.new('QA | Encoded movie');bpy.context.window.scene=s
seq=s.sequence_editor_create();strip=seq.strips.new_movie('Walking verification',str(OUT/'persona_city_walking.mp4'),channel=1,frame_start=1)
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.use_sequencer=True;s.render.use_compositing=False;s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG'
for frame in [12,48]:
    s.frame_set(frame);s.render.filepath=str(OUT/('decoded_'+str(frame)+'.png'));bpy.ops.render.render(write_still=True,scene=s.name)
print('FINAL_VIDEO_FRAMES_DECODED',flush=True)
