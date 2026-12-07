"""Three purposeful eye-height source views; never saves camera overrides."""
import bpy,sys
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'.work/ProgressionQA';OUT.mkdir(parents=True,exist_ok=True)
for name,eye,target in [('01 | HUB',(8,-9,1.7),(0,0,1)),('02 | Construction',(0,-16,1.7),(0,0,5)),('03 | Casino',(0,-2,1.7),(0,2,1.3))]:
    if '--' in sys.argv and name[:2] not in sys.argv[sys.argv.index('--')+1:]:continue
    s=bpy.data.scenes[name];bpy.context.window.scene=s
    def enable(l):
        l.exclude=False
        for c in l.children:enable(c)
    enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
    c=s.camera;c.location=eye;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();c.data.type='PERSP';c.data.lens=24;c.data.clip_end=1000
    s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True
    s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100;s.render.filepath=str(OUT/(name[:2]+'.png'))
    bpy.ops.render.render(write_still=True)
print('PROGRESSION_SOURCE_VIEWS_OK')
