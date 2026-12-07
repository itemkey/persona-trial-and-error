"""Render the saved master to resumable full-resolution frames, then encode the delivery."""
import bpy,sys,json,time,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';FRAMES=OUT/'Rendered';FRAMES.mkdir(exist_ok=True)
s=bpy.context.scene;assert s.name=='Fashion | City';assert s.frame_end==573
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=15
times=[]
for frame in range(1,574):
    dest=FRAMES/f'city_{frame:05d}.png'
    if dest.exists() and dest.stat().st_size>100000:continue
    s.frame_set(frame);s.render.filepath=str(dest);start=time.perf_counter();bpy.ops.render.render(write_still=True);times.append(time.perf_counter()-start)
    if frame%12==0 or frame==1:
        (OUT/'render_progress.json').write_text(json.dumps({'frame':frame,'total':573,'mean_seconds':sum(times[-30:])/len(times[-30:])}),encoding='utf-8')
        print('ITEM2_VIDEO_PROGRESS',frame,flush=True)
sys.path.insert(0,str(OUT/'python_libs'));import imageio_ffmpeg
ff=imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ff,'-y','-hide_banner','-loglevel','warning','-framerate','30000/1001','-start_number','1','-i',str(FRAMES/'city_%05d.png'),'-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(OUT/'PERSONA_ITEM2.mp4')],check=True)
(OUT/'render_timing.json').write_text(json.dumps({'rendered_frames':len(times),'mean_warm_seconds':sum(times[1:])/max(1,len(times)-1),'total_render_seconds':sum(times),'video_frames':573,'duration_seconds':19.1191},indent=2),encoding='utf-8')
print('ITEM2_VIDEO_COMPLETE',flush=True)
