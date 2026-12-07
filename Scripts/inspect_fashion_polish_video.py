"""Decode two final video frames for visual QA without rerendering the scene."""
import bpy,json
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=Path(bpy.path.abspath(bpy.context.scene.render.filepath)).parent
s=bpy.data.scenes.new('QA | Final encoded video');bpy.context.window.scene=s
seq=s.sequence_editor_create();seq.strips.new_movie('Final city video',str(OUT/'persona_city_final.mp4'),channel=1,frame_start=1)
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.use_sequencer=True;s.render.use_compositing=False;s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG'
samples={}
for frame in [12,13,30,48,49]:
    s.frame_set(frame);s.render.filepath=str(OUT/('decoded_%02d.png'%frame));bpy.ops.render.render(write_still=True,scene=s.name)
    im=bpy.data.images.load(s.render.filepath,check_existing=False)
    a=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(a);a=a.reshape(1080,1920,4)[:,:,:3][::-1].copy();bpy.data.images.remove(im)
    samples[frame]=a
report=[]
for a,b in [(12,13),(48,49),(12,48)]:
    pair={'frames':[a,b]}
    for name,region in [('close_wall',(slice(120,800),slice(1300,1850))),('distant_facades',(slice(100,600),slice(350,800))),('asphalt',(slice(940,1070),slice(50,300)))]:
        d=np.abs(samples[a][region]-samples[b][region]);pair[name]={'mean_rgb_8bit':float(d.mean()*255),'p99_rgb_8bit':float(np.quantile(d,.99)*255),'mean_brightness_drift_8bit':float(abs(samples[a][region].mean()-samples[b][region].mean())*255)}
    report.append(pair)
(OUT/'encoded_video_stability.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('FINAL_MOVIE_DECODED',flush=True)
