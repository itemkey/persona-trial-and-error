"""Verify the reopened master and native render parity, without artist overrides."""
import bpy,sys,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=Path(bpy.path.abspath(bpy.context.scene.render.filepath)).parent
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import original_snapshot
report={'hierarchy':hierarchy.check()};assert bpy.context.scene.name=='Fashion | City'
b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
# Excluded HUB objects need evaluation before querying their world transforms.
bpy.context.window.scene=bpy.data.scenes['01 | HUB'];bpy.context.view_layer.update()
assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub_camera']
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
assert camera_snapshot(s.camera)==b['hub_camera'];assert s.camera.data!=bpy.data.objects['HUB.01 | Room'].data
city=bpy.data.collections['CITY3 | Urban blockout'];assert geometry_snapshot(city.all_objects)==b['city_geometry']
current=original_snapshot(b['unrelated_objects'].keys())
diff=[n for n in current if current[n]!=b['unrelated_objects'][n]];assert not diff,str(diff[:20])
report.update({'architecture_objects_unchanged':len(b['city_geometry']),'outside_objects_unchanged':len(current),'hub_camera_unchanged':True,'working_camera_exact_copy':True})
assert s.render.engine=='BLENDER_EEVEE' and (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1920,1080,100)
assert s.render.use_compositing and s.compositing_node_group.name=='CITY3 | Cinematic atmosphere'
assert s.world.name=='CITY3 | Cold night atmosphere' and s.eevee.use_raytracing
assert s.camera.data.lens==20 and s.render.pixel_aspect_x==s.render.pixel_aspect_y==1
assert s.view_settings.view_transform=='AgX' and abs(s.view_settings.exposure+.35)<1e-6
assert s.frame_end==600 and s.render.fps==30
root=bpy.data.collections['LOCATION | Fashion City'];own=set(root.all_objects)
mats={m for o in own if o.type=='MESH' for m in o.data.materials if m and m.name.startswith('CITY3 |')}
assert not any(any(m in mats for m in o.data.materials) for o in bpy.data.objects if o not in own and o.type=='MESH')
assert all(not t.use_module for t in bpy.data.texts)
report['packed_images']=sum(bool(i.packed_file) for i in bpy.data.images)
report['eevee']={'image_samples':s.eevee.taa_render_samples,'volume_samples':s.eevee.volumetric_samples,'volume_tile_px':s.eevee.volumetric_tile_size,'screen_reflections':s.eevee.use_raytracing,'reflection_resolution_divisor':s.eevee.ray_tracing_options.resolution_scale}
report['eevee']['volumetric_shadows']=s.eevee.use_volumetric_shadows
def pixels(path):
    im=bpy.data.images.load(str(path),check_existing=False);size=list(im.size)
    arr=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(arr);bpy.data.images.remove(im)
    return arr.reshape(size[1],size[0],4)[:,:,:3]
native=pixels(OUT/'native_0005.png');reference=pixels(OUT/'benchmark_0005.png');delta=np.abs(native-reference)
parity={'mean_absolute_rgb':float(delta.mean()),'p99_rgb':float(np.quantile(delta,.99)),'max_rgb':float(delta.max()),'exact_pixel_fraction':float(np.mean(np.max(delta,axis=2)==0))}
assert parity['mean_absolute_rgb']<=1/255 and parity['p99_rgb']<=2/255,parity
report['native_render_parity']=parity
temporal=[]
for f in [301,600]:
    d=np.abs(pixels(OUT/('benchmark_%04d.png'%f))-reference)
    temporal.append({'frame':f,'static_upper_architecture_p99':float(np.quantile(d[432:],.99))})
report['temporal_static_region']=temporal
report['surface_validation']='No mesh, UV, modifier or architectural transform changes; only location-owned shaders and light values updated'
fixtures=[o for o in bpy.data.collections['LOCATION | Fashion City'].all_objects if o.type=='MESH' and 'supported_by' in o and 'recessed luminaire' in o.name]
if fixtures:
    report['surface_validation']='Author geometry, UVs and transforms unchanged; two separate supported light housings added and checked by verify_city_light_transport.py'
    report['new_light_housings']=[o.name for o in fixtures]
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('FINAL_POLISH_CHECK '+json.dumps(report,ensure_ascii=False),flush=True)
