"""Read-only background previews / warm timing of the saved author CITY3 atmosphere."""
import bpy,sys,argparse,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphere'
p=argparse.ArgumentParser();p.add_argument('--draft',action='store_true');p.add_argument('--benchmark',action='store_true');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
if s.get('angels_enabled'):OUT=ROOT/'Artifacts/FashionAtmosphereV2'
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.resolution_percentage=100
if args.draft:s.render.resolution_x=1120;s.render.resolution_y=630;s.eevee.taa_render_samples=64
frames=[1,301,600,1] if args.benchmark else [1];timings=[]
for i,f in enumerate(frames):
    s.frame_set(f);name='draft' if args.draft else ('persona_city_near_fog' if s.get('angels_enabled') else 'persona_city_atmosphere')
    if args.benchmark and i<3:name='benchmark_'+str(f).zfill(4)
    s.render.filepath=str(OUT/(name+'.png'));start=time.perf_counter()
    bpy.ops.render.render(write_still=True,scene=s.name);seconds=time.perf_counter()-start
    timings.append({'frame':f,'seconds':seconds});print('FRAME_TIME '+json.dumps(timings[-1]),flush=True)
if args.benchmark:
    avg=sum(x['seconds'] for x in timings[1:])/len(timings[1:]);report={'measurements':timings,'warm_average_s':avg,'estimated_600_frames_minutes':avg*10,'resolution':[s.render.resolution_x,s.render.resolution_y]}
    (OUT/'benchmark.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('BENCHMARK '+json.dumps(report),flush=True)
