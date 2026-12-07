"""Render the SAVED startup scene without substituting artistic settings."""
import bpy,sys,argparse,json,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--benchmark',action='store_true');p.add_argument('--video',action='store_true');p.add_argument('--frame',type=int,default=1)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.context.scene;assert s.name=='Fashion | City','Master did not open in the approved scene'
OUT=Path(bpy.path.abspath(s.render.filepath)).parent
if args.video:
    s.frame_start=1;s.frame_end=60
    s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.ffmpeg_preset='GOOD'
    s.render.filepath=str(OUT/'persona_city_final.mp4')
    started=time.perf_counter();bpy.ops.render.render(animation=True);elapsed=time.perf_counter()-started
    report={'frames':60,'fps':s.render.fps/s.render.fps_base,'total_seconds':elapsed,'average_seconds':elapsed/60,'estimate_600_minutes':elapsed/6}
    (OUT/'video_timing.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('VIDEO_TIMING '+json.dumps(report),flush=True)
else:
    frames=[5,301,600,1] if args.benchmark else [args.frame];timings=[]
    for index,frame in enumerate(frames):
        s.frame_set(frame)
        filename='benchmark_%04d.png'%frame if args.benchmark and index<3 else 'persona_city_final.png'
        s.render.filepath=str(OUT/filename);started=time.perf_counter();bpy.ops.render.render(write_still=True)
        timings.append({'frame':frame,'seconds':time.perf_counter()-started});print('FRAME_TIMING '+json.dumps(timings[-1]),flush=True)
    if args.benchmark:
        avg=sum(t['seconds'] for t in timings[1:])/3
        (OUT/'benchmark.json').write_text(json.dumps({'frames':timings,'warm_seconds':avg,'estimate_600_minutes':avg*10},indent=2),encoding='utf-8')
