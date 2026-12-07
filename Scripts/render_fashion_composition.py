"""Read-only composition / final render of the saved master."""
import bpy,sys,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionRebuild'
p=argparse.ArgumentParser();p.add_argument('--mode',choices=['blockout','draft','final'],default='draft');args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1)
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.resolution_percentage=100
s.render.resolution_x=1920 if args.mode=='final' else 1120
s.render.resolution_y=1080 if args.mode=='final' else 630
s.eevee.taa_render_samples=80 if args.mode=='final' else 32
s.eevee.volumetric_samples=64 if args.mode=='final' else 32
if args.mode=='blockout':
    bpy.data.objects['CITY2 | Atmospheric volume'].hide_render=True
    bpy.data.materials['CITY2 | Light court rear wall'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.4
    s.render.use_compositing=False
s.render.filepath=str(OUT/('persona_city_'+args.mode+'.png'))
bpy.ops.render.render(write_still=True,scene=s.name)
print('COMPOSITION_RENDER_OK '+s.render.filepath,flush=True)
