
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,time
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Grounding';sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City';assert s.frame_current==518
b=json.loads((OUT/'before.json').read_text(encoding='utf-8'));rows=json.loads((OUT/'sole_baselines.json').read_text())
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
assert camera_snapshot(s.camera)==b['camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub']
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];assert geometry_snapshot([actor])==b['plate']
assert actor.visible_shadow and actor.active_material.use_transparent_shadow
assert not actor.active_material.use_backface_culling_shadow
old=bpy.data.objects['FH ITEM2 | Soft silhouette contact on wall'];assert old.hide_render and old.hide_viewport
assert actor.data.users==1 and actor.data.shape_keys.users==1
# Every sampled opaque sole touches the unchanged ground; the planar mesh itself is
# intentionally partly transparent / below the ground. No duplicate contact planes.
base=actor.data.shape_keys.key_blocks['Basis'];key=actor.data.shape_keys.key_blocks['Ground contact — automatic source alignment'];errors=[]
for r in rows:
    s.frame_set(r['frame'])
    p=base.data[0].co.lerp(base.data[3].co,r['bottom_v'])+Vector((0,0,key.value))
    errors.append(abs((actor.matrix_world@p).z-.002))
assert max(errors)<1e-5
s.frame_set(518);bpy.context.view_layer.update()
assert len(actor.data.polygons)==1 and len(actor.data.vertices)==4 and actor.data.polygons[0].area>0
assert (actor.matrix_world.to_3x3()@actor.data.polygons[0].normal).normalized().y<-.99
alpha_nodes=[n for n in actor.active_material.node_tree.nodes if n.type=='TEX_IMAGE']
assert all(n.image and n.image.source=='SEQUENCE' and n.image_user.frame_duration==573 and n.image_user.use_auto_refresh for n in alpha_nodes)
assert all(Path(bpy.path.abspath(n.image.filepath)).exists() for n in alpha_nodes)
surface=[];volume=[]
for o in bpy.data.collections['LOCATION | Fashion City'].all_objects:
    if o.type!='LIGHT' or not o.visible_get() or o.hide_render:continue
    d=o.data
    if d.diffuse_factor>0 or d.specular_factor>0:
        assert d.use_shadow,o.name;surface.append(o.name)
    elif d.volume_factor>0:volume.append(o.name)
assert s.eevee.use_fast_gi and s.eevee.use_raytracing and s.eevee.use_shadows
report={'architecture_unchanged':True,'camera_and_hub_unchanged':True,'plate_base_mesh_and_uv_unchanged':True,'sole_frames_checked':len(rows),'sole_max_height_error_m':max(errors),'no_new_shadow_geometry':True,'surface_shadow_lights':len(surface),'volume_only_lights':len(volume),'hierarchy':hierarchy.check()}
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('GROUNDING_CHECK',json.dumps(report,ensure_ascii=False),flush=True)
if '--save-docs' in sys.argv:
    for name,file in [('READ ME | City fog and filmed character','FASHION_FOG_CONTROLS.md'),('READ ME | Automatic object shadows and contact','CITY3_OBJECT_INTEGRATION.md')]:
        t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write((ROOT/'Docs'/file).read_text(encoding='utf-8'));t.use_module=False
    s.render.filepath='//../Artifacts/Item2Grounding/persona_item2_grounded.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
if '--alternate' in sys.argv:
    # An independent view and different filmed pose: no shadow settings are altered.
    original=s.camera;cam=original.copy();cam.data=original.data.copy();cam.animation_data_clear();cam.name='TEST alternate view'
    col=bpy.data.collections['CITY3 | Atmosphere and lighting'];col.objects.link(cam)
    cam.location=(1.1,-2.15,1.5);cam.rotation_euler=(Vector((1.6,2.5,1.1))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam;s.frame_set(223)
    mat=bpy.data.materials.new('TEST neutral objects');mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.3,.3,.3,1)
    for loc,kind in [((.4,1,.35),'CUBE'),((.3,3,.4),'SPHERE')]:
        if kind=='CUBE':bpy.ops.mesh.primitive_cube_add(size=.7,location=loc)
        else:bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=.4,location=loc)
        o=bpy.context.object
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o);o.data.materials.append(mat)
    s.render.resolution_percentage=67;s.render.filepath=str(OUT/'alternate_camera_test.png');bpy.ops.render.render(write_still=True)
    print('ALTERNATE_CAMERA_TEST_ONLY_NOT_SAVED',flush=True)
