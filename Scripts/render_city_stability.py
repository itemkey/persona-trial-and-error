"""Two-second static video check, with the saved camera and no added movement."""
import bpy,time,json,sys,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphere'
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
walking=bool(s.get('angels_enabled'));count=90 if walking else 60
p=argparse.ArgumentParser();p.add_argument('--frames',type=int);args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.frames:count=args.frames
if walking:OUT=ROOT/'Artifacts/FashionAtmosphereV2'
s.frame_start=1;s.frame_end=count;s.render.fps=30;s.render.fps_base=1
s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.ffmpeg_preset='GOOD'
s.render.filepath=str(OUT/('persona_city_walking.mp4' if walking else 'persona_city_stability.mp4'))
times=[];started=time.perf_counter();previous=started
def done(scene,*args):
    global previous
    now=time.perf_counter();times.append({'frame':scene.frame_current,'seconds':now-previous});previous=now
    print('STABILITY_FRAME',scene.frame_current,round(times[-1]['seconds'],3),flush=True)
bpy.app.handlers.render_write.append(done)
bpy.ops.render.render(animation=True,scene=s.name)
bpy.app.handlers.render_write.remove(done)
duration=time.perf_counter()-started
report={'frames':count,'fps':30,'clip_duration_s':count/30,'resolution':[1920,1080],
        'static_camera':True,'walking_angels':walking,'total_render_seconds':duration,
        'frame_timings':times,'wall_average_s':duration/count,
        'estimated_600_frames_minutes':duration/count*10}
(OUT/'stability.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('STABILITY_COMPLETE '+json.dumps({k:v for k,v in report.items() if k!='frame_timings'}),flush=True)
