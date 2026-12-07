
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,math,sys,time
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Grounding';s=bpy.context.scene;s.frame_set(518)
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground']
assert actor.data.shape_keys is None
rows=json.loads((OUT/'sole_baselines.json').read_text())
# Opaque silhouette, not the transparent image rectangle, defines the support baseline.
# Bake ordinary shape-key animation, without handlers, expressions or per-shot projections.
actor.shape_key_add(name='Basis');key=actor.shape_key_add(name='Ground contact — automatic source alignment');key.slider_min=-1;key.slider_max=1
for v in key.data:v.co.z+=1
world=[actor.matrix_world@v.co for v in actor.data.vertices];bottom=world[0].z;height=world[3].z-world[0].z;zscale=(actor.matrix_world.to_3x3()@Vector((0,0,1))).z
align=[]
for r in rows:
    foot=bottom+height*r['bottom_v'];offset=(.002-foot)/zscale;key.value=offset;key.keyframe_insert('value',frame=r['frame']);align.append(offset)
actor.data.shape_keys['purpose']='Automatic opaque-sole alignment to Z=0 for the 573 native frames. Standard editable keyframes; no camera dependence.'
actor['ground_contact']='Opaque sole baseline corrected to 2 mm above the ground. Moving the object changes its placement normally.'
fill=bpy.data.objects['CITY3 | Forecourt soft return'];fill.location=(-4,-1,3.8);fill.rotation_euler=(Vector((1,3,.8))-fill.location).to_track_quat('-Z','Y').to_euler();fill.data.energy=2000;fill.data.size=1;fill.data.size_y=1.4
# Screen-space reflection already covers the visible forecourt. The extra planar
# capture doubled geometry/shadow work without a useful visible gain on rough asphalt.
probe=bpy.data.objects['CITY3 | Ground reflections — automatic'];data=probe.data;bpy.data.objects.remove(probe,do_unlink=True);bpy.data.lightprobes.remove(data)
e=s.eevee;e.taa_render_samples=64;e.shadow_ray_count=2;e.shadow_step_count=8;e.fast_gi_ray_count=2;e.fast_gi_step_count=12
s.frame_set(518);bpy.context.view_layer.update()
s.render.resolution_percentage=100;s.render.filepath=str(OUT/'persona_item2_grounded.png')
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
times=[]
for label in ['cold','warm']:
    t=time.perf_counter();bpy.ops.render.render(write_still=True);times.append(time.perf_counter()-t);print('RENDER_SECONDS',label,times[-1],flush=True)
(OUT/'render_timing.json').write_text(json.dumps({'frame':518,'seconds':times,'sole_offset_range_m':[min(align),max(align)]},indent=2))
