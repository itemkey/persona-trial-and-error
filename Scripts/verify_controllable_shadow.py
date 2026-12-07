
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,math,time
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/ControllableShadow';sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City';assert s.frame_current==518
b=json.loads((OUT/'before.json').read_text(encoding='utf-8'))
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];shadow=bpy.data.objects['FH ITEM2 | Shadow — editable silhouette']
assert camera_snapshot(s.camera)==b['camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub']
assert geometry_snapshot([actor])==b['source'];assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
assert not actor.visible_shadow and not shadow.visible_shadow
assert bpy.data.objects['FH ITEM2 | Soft silhouette contact on wall'].hide_render
assert shadow.active_material!=actor.active_material and shadow.active_material.users==1
group=bpy.data.node_groups['PERSONA | Shadow'];assert not any(n.type=='TEX_IMAGE' for n in group.nodes)
assert not any(n.type in {'OBJECT_INFO','CAMERA'} for n in group.nodes)
tex=shadow.active_material.node_tree.nodes['SOURCE — choose image or video'];src=actor.active_material.node_tree.nodes['Native RGBA · 573 frames']
assert tex.image!=src.image and tex.image.filepath==src.image.filepath
for prop in ['frame_start','frame_duration','frame_offset','use_auto_refresh','use_cyclic']:assert getattr(tex.image_user,prop)==getattr(src.image_user,prop)
assert Path(bpy.path.abspath(tex.image.filepath)).exists()
assert shadow.data!=actor.data and shadow.data.shape_keys!=actor.data.shape_keys
assert shadow.data.shape_keys.animation_data.action!=actor.data.shape_keys.animation_data.action
c=shadow.constraints['Follow source X Y + heading'];assert c.target==actor
assert c.use_location_x and c.use_location_y and c.use_rotation_z
assert not any([c.use_location_z,c.use_rotation_x,c.use_rotation_y,c.use_scale_x,c.use_scale_y,c.use_scale_z])
def update():bpy.context.view_layer.update()
def err(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
update();sm=shadow.matrix_world.copy();ab=actor.matrix_basis.copy();sl=shadow.location.copy();cam=s.camera;cb=cam.matrix_basis.copy()
original_location=actor.location.copy();original_rotation=actor.rotation_euler.copy();original_scale=actor.scale.copy()
def restore_actor():
    actor.location=original_location;actor.rotation_euler=original_rotation;actor.scale=original_scale
actor.location.x+=.6;actor.location.y-=.4;update();assert (shadow.matrix_world.translation-sm.translation-Vector((.6,-.4,0))).length<1e-5
restore_actor();actor.location.z+=1.2;update();assert err(shadow.matrix_world,sm)<1e-5
restore_actor();actor.rotation_euler.z+=.2;update();pivot=Vector((ab.translation.x,ab.translation.y,0));expect=Matrix.Translation(pivot)@Matrix.Rotation(.2,4,'Z')@Matrix.Translation(-pivot)@sm;assert err(shadow.matrix_world,expect)<1e-5
restore_actor();actor.rotation_euler.x+=.3;update();assert err(shadow.matrix_world,sm)<1e-5
restore_actor();update();shadow.location.x+=.25;update();assert (shadow.matrix_world.translation-sm.translation).length>.24;assert err(actor.matrix_basis,ab)<1e-6
shadow.location=sl;cam.location.x+=.3;update();assert err(shadow.matrix_world,sm)<1e-5;cam.matrix_basis=cb;update()
rows={r['frame']:r for r in json.loads((ROOT/'Artifacts/Item2Grounding/sole_baselines.json').read_text())};frame_results=[]
for frame in [1,223,400,518,573]:
    s.frame_set(frame);update();dg=bpy.context.evaluated_depsgraph_get()
    def verts(o):
        eo=o.evaluated_get(dg);me=eo.to_mesh();v=[eo.matrix_world@x.co for x in me.vertices];eo.to_mesh_clear();return v
    sv=verts(shadow);av=verts(actor);fv=rows[frame]['bottom_v']
    sp=sv[0]+(sv[1]-sv[0])*.5+(sv[3]-sv[0])*fv;ap=av[0]+(av[1]-av[0])*.5+(av[3]-av[0])*fv
    gap=max(abs(v.z-.015) for v in sv);footgap=Vector((sp.x-ap.x,sp.y-ap.y,0)).length
    assert gap<1e-5 and footgap<1e-5,(frame,gap,footgap)
    assert min(v.x for v in sv)>-360 and max(v.x for v in sv)<220 and min(v.y for v in sv)>-55 and max(v.y for v in sv)<430
    frame_results.append({'frame':frame,'ground_clearance_m':sp.z,'foot_xy_error_m':footgap})
s.frame_set(518);update()
assert geometry_snapshot([actor])==b['source']
assert len(shadow.data.polygons)==1 and len(set(tuple(v.co) for v in shadow.data.vertices))==4
assert shadow.data.polygons[0].normal.z>.99 and shadow.data.polygons[0].area>1
assert all(abs(v.co.z)<1e-6 for k in shadow.data.shape_keys.key_blocks for v in k.data)
report={'source_geometry_camera_and_architecture_unchanged':True,'no_double_cast_shadow':True,'generic_mask_group_has_no_image_or_camera_dependency':True,'independent_material_image_mesh_and_action':True,'follow_xy_heading_and_independent_edits':True,'height_tilt_and_camera_ignored':True,'single_plane_clearance_no_coincident_ground_faces':True,'frames':frame_results,'hierarchy':hierarchy.check()}
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('SHADOW_CHECK',json.dumps(report,ensure_ascii=False),flush=True)
if '--save-docs' in sys.argv:
    for name,file in [('READ ME | Editable silhouette shadows','EDITABLE_SILHOUETTE_SHADOWS.md'),('READ ME | Automatic object shadows and contact','CITY3_OBJECT_INTEGRATION.md'),('READ ME | City fog and filmed character','FASHION_FOG_CONTROLS.md')]:
        t=bpy.data.texts.get(name) or bpy.data.texts.new(name);t.clear();t.write((ROOT/'Docs'/file).read_text(encoding='utf-8'));t.use_module=False
    bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
if '--preview-motion' in sys.argv:
    # Test another video pose and actor placement from a detached camera copy.
    mc=s.camera;testcam=mc.copy();testcam.data=mc.data.copy();testcam.animation_data_clear();bpy.data.collections['FH | ITEM2 filmed character'].objects.link(testcam)
    testcam.matrix_world=mc.matrix_world.copy();testcam.location.y-=.3;s.camera=testcam;s.frame_set(223);actor.location.x+=.28
    s.render.resolution_percentage=67;s.render.filepath=str(OUT/'motion_and_follow_check.png');bpy.ops.render.render(write_still=True)
    print('PREVIEW_NOT_SAVED_TO_MASTER',flush=True)
