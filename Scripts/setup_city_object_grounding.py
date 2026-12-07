"""Camera-independent Eevee shadows / contact / planar reflections. No painted shadows."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy, sys, json, shutil, math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'Artifacts/Item2Grounding'; MASTER=PERSONA_MASTER
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;s.frame_set(518);bpy.context.view_layer.update()
b=json.loads((OUT/'before.json').read_text(encoding='utf-8'))
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
assert camera_snapshot(s.camera)==b['camera']
backup=OUT/'persona_01_before_grounding.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
# Remove the obsolete camera-projected mask from rendering. Keep the editable object as archive.
old=bpy.data.objects['FH ITEM2 | Soft silhouette contact on wall'];old.hide_render=True;old.hide_viewport=True
old['purpose']='DISABLED: old camera-projected shadow, superseded by standard Eevee shadow maps.'
city=bpy.data.collections['LOCATION | Fashion City']; lightcol=bpy.data.collections['CITY3 | Atmosphere and lighting']
changed=[]
for o in city.all_objects:
    if o.type!='LIGHT' or not o.visible_get() or o.hide_render:continue
    d=o.data
    if not d.use_shadow:changed.append(o.name)
    d.use_shadow=True
    d.shadow_buffer_clip_start=.01
    d.shadow_jitter_overblur=1
    if d.type=='SUN':
        d.angle=math.radians(5)
        d.use_shadow_jitter=True
    elif d.type=='SPOT':
        d.shadow_soft_size=2
        d.use_shadow_jitter=True
# The return is a fixed environmental light, not a lamp linked to a particular actor or camera.
fill=bpy.data.objects['FH ITEM2 | Soft return from city openings']
for c in list(fill.users_collection):c.objects.unlink(fill)
lightcol.objects.link(fill)
fill.name='CITY3 | Forecourt soft return';fill.data.name=fill.name
fill.location=(-3,-1,5)
fill.rotation_euler=(Vector((2,2,1))-fill.location).to_track_quat('-Z','Y').to_euler()
fill.data.energy=700;fill.data.size=1.2;fill.data.size_y=2.4
fill.data.use_shadow_jitter=True;fill.data.volume_factor=.015;fill.data.specular_factor=.3
fill['purpose']='Fixed forecourt bounce: illuminates and casts automatic shadows for all added objects; independent of camera.'
e=s.eevee;e.use_shadows=True;e.use_raytracing=True;e.use_fast_gi=True
e.fast_gi_method='AMBIENT_OCCLUSION_ONLY';e.fast_gi_distance=3;e.fast_gi_thickness_near=.15
e.fast_gi_quality=.5;e.fast_gi_step_count=16;e.fast_gi_ray_count=4;e.fast_gi_resolution='2'
e.fast_gi_bias=.03
e.shadow_ray_count=4;e.shadow_step_count=12
# A real planar probe captures all objects above the city ground, including animated alpha cards.
name='CITY3 | Ground reflections — automatic'
data=bpy.data.lightprobes.new(name,'PLANE');probe=bpy.data.objects.new(name,data);lightcol.objects.link(probe)
probe.location=(-70,187.5,.025);probe.scale=(290,242.5,1)
data.influence_distance=.15;data.clip_start=.001
probe['purpose']='Planar reflection of the real city ground at Z=0. Not an image copy or camera projection.'
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];m=actor.active_material
m.surface_render_method='DITHERED';m.use_transparent_shadow=True;m.use_backface_culling=False;m.use_backface_culling_shadow=False
actor.visible_shadow=True;actor.visible_glossy=True
# Make the existing broad shading normal rotate with the card, rather than the old camera.
nt=m.node_tree;n=nt.nodes;l=nt.links
v=actor.data.vertices;right=(v[1].co-v[0].co).normalized();up=(v[3].co-v[0].co).normalized();front=right.cross(up).normalized()
n['Vector Math'].inputs[0].default_value=right;n['Vector Math.001'].inputs[0].default_value=front
transform=n.new('ShaderNodeVectorTransform');transform.name='Local fabric normals follow object rotation';transform.vector_type='NORMAL';transform.convert_from='OBJECT';transform.convert_to='WORLD'
l.new(n['Vector Math.002'].outputs[0],transform.inputs[0]);l.new(transform.outputs[0],n['Fine cloth relief — no geometry displacement'].inputs['Normal'])
transform.location=(n['Vector Math.002'].location.x+250,n['Vector Math.002'].location.y)
s.render.filepath=str(OUT/'system_pass1.png')
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
print('SYSTEM_SETUP',json.dumps({'enabled_shadow_lights':changed,'probe':probe.name,'fast_gi':e.fast_gi_method}),flush=True)
bpy.ops.render.render(write_still=True)
