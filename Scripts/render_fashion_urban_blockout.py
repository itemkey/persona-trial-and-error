"""Read-only saved-master clay render, with optional small camera-offset diagnostics."""
import bpy,sys,argparse,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionUrbanBlockout'
p=argparse.ArgumentParser();p.add_argument('--draft',action='store_true');p.add_argument('--offset',type=int,default=0);args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1)
if args.offset:
    base=bpy.data.objects['FH | Camera composition'];base.location.x+=args.offset*.06
    base.location.y-=args.offset*.06;base.rotation_euler.z+=math.radians(args.offset*.3)
s.render.resolution_x=1120 if args.draft else 1920;s.render.resolution_y=630 if args.draft else 1080
s.render.resolution_percentage=100;s.eevee.taa_render_samples=32 if args.draft else 80
tag=('draft' if args.draft else 'clay')+(('_offset_'+str(args.offset)) if args.offset else '')
s.render.filepath=str(OUT/(tag+'.png'));bpy.ops.render.render(write_still=True,scene=s.name)
print('CLAY_RENDERED '+s.render.filepath,flush=True)
