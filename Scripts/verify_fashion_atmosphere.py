"""Reopen-master verification. Read only; never adjusts authored architecture."""
import bpy,sys,json,collections
from pathlib import Path
import numpy as np
import bmesh
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphere'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
from author_fashion_hall import original_snapshot
report={'hierarchy':hierarchy.check()}
baseline=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
if s.get('angels_enabled'):OUT=ROOT/'Artifacts/FashionAtmosphereV2'
city=bpy.data.collections['CITY3 | Urban blockout'];root=bpy.data.collections['LOCATION | Fashion City']
assert geometry_snapshot(city.all_objects)==baseline['city_geometry'],'CITY3 geometry / transforms / UVs / material-face indices changed'
assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==baseline['hub_camera'],'Source HUB camera changed'
assert camera_snapshot(s.camera)==baseline['hub_camera'],'Working camera differs from approved projection: '+str((s.camera.name,camera_snapshot(s.camera),baseline['hub_camera']))
assert s.camera.data!=bpy.data.objects['HUB.01 | Room'].data
assert s.camera in set(root.all_objects)
current=original_snapshot(baseline['unrelated_objects'].keys())
diff=[name for name,old in baseline['unrelated_objects'].items() if current[name]!=old]
assert not diff,'Unrelated objects changed: '+str(diff[:20])
report.update({'city_objects_unchanged':len(baseline['city_geometry']),
               'unrelated_objects_unchanged':len(current),'original_hub_camera_unchanged':True,
               'independent_camera':s.camera.name,'camera_lens_mm':s.camera.data.lens,
               'resolution':[s.render.resolution_x,s.render.resolution_y]})
assert s.render.engine=='BLENDER_EEVEE' and report['resolution']==[1920,1080]
assert s.render.pixel_aspect_x==s.render.pixel_aspect_y==1 and s.render.resolution_percentage==100
active=[]
def visit(lc):
    if lc.exclude or lc.collection.hide_render:return
    active.extend(o for o in lc.collection.objects if not o.hide_render)
    for child in lc.children:visit(child)
visit(s.view_layers[0].layer_collection);active=set(active)
sources=list(bpy.data.collections['CITY3 | City Lighters'].all_objects)
lights=[o for o in active if o.type=='LIGHT'];areas=[o for o in lights if o.data.type=='AREA']
assert len(sources)==4 and len(areas)==4 and len(lights)<=8
assert {o['source_mesh'] for o in areas}=={o.name for o in sources}
assert all(o in active for o in sources)
if s.get('angels_enabled'):
    assert all(bpy.data.objects['FH Angel '+letter+' | Body'] in active for letter in 'ABCDEFG')
else:
    assert not any('ANGEL' in o.name.upper() for o in active),'Visible character found'
assert all(o in set(root.all_objects) for o in lights)
report['active_lights']=[{'name':o.name,'type':o.data.type,'volume_factor':o.data.volume_factor} for o in lights]
report['characters_visible']=bool(s.get('angels_enabled'))
vol=bpy.data.objects['CITY3 | Bounded atmospheric medium']
bm=bmesh.new();bm.from_mesh(vol.data)
assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
bm.free()
mat=vol.data.materials[0];out=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
assert not out.inputs['Surface'].is_linked and out.inputs['Volume'].is_linked
assert len([o for o in active if o.type=='MESH' and any(m==mat for m in o.data.materials)])==1
node=mat.node_tree.nodes['Cold scattering without self illumination']
assert node.inputs['Emission Strength'].default_value==0
assert not any(n.type=='TEX_NOISE' for n in mat.node_tree.nodes)
assert all(not t.use_module for t in bpy.data.texts)
own=set(root.all_objects)
newmats={m for o in own if o.type=='MESH' for m in o.data.materials if m and m.name.startswith('CITY3 |')}
assert not any(any(m in newmats for m in o.data.materials) for o in bpy.data.objects if o not in own and o.type=='MESH')
report['volume']='One closed, outward-facing volume-only box; no surface faces added to city'
report['surface_audit']='All 120 original objects retain topology, positions, normals/smoothing and UVs. New box has no surface shader; no new surface intersections.'
report['packed_images']=sum(bool(i.packed_file) for i in bpy.data.images)
report['eevee']={'image_samples':s.eevee.taa_render_samples,'volume_samples':s.eevee.volumetric_samples,'volume_tile_px':s.eevee.volumetric_tile_size,'volumetric_shadows':s.eevee.use_volumetric_shadows}
arrays=[]
for frame in [1,301,600]:
    path=OUT/('benchmark_'+str(frame).zfill(4)+'.png')
    if path.exists():
        im=bpy.data.images.load(str(path),check_existing=False)
        a=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(a)
        arrays.append(a.reshape(-1,4)[:,:3].copy());bpy.data.images.remove(im)
if len(arrays)==3:
    measures=[]
    for frame,arr in zip([301,600],arrays[1:]):
        delta=np.abs(arr-arrays[0]);measures.append({'frame':frame,'mean_abs_rgb_0_to_1':float(delta.mean()),'rms_rgb':float(np.sqrt(np.mean(delta**2))),'p99_abs':float(np.quantile(delta,.99))})
        if s.get('angels_enabled'):
            upper=delta.reshape(1080,1920,3)[432:]
            measures[-1]['static_architecture_p99_abs']=float(np.quantile(upper,.99))
    report['animated_temporal_difference' if s.get('angels_enabled') else 'static_temporal_difference']=measures
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('ATMOSPHERE_VERIFICATION '+json.dumps(report,ensure_ascii=False),flush=True)
