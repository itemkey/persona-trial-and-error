"""Read-only render proving the real-light contribution with source meshes unchanged."""
import bpy,json
import numpy as np
from pathlib import Path
OUT=Path(bpy.path.abspath(bpy.context.scene.render.filepath)).parent;s=bpy.context.scene;s.frame_set(1)
for ob in bpy.data.collections['CITY3 | Atmosphere and lighting'].all_objects:
    if ob.type=='LIGHT' and ob.data.type!='SUN':ob.data.energy=0
s.render.filepath=str(OUT/'diagnostic_emitters_without_real_lights.png');bpy.ops.render.render(write_still=True)
def pixels(path):
    im=bpy.data.images.load(str(path),check_existing=False);a=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(a);a=a.reshape(im.size[1],im.size[0],4)[::-1,:,:3].copy();bpy.data.images.remove(im);return a
actual=pixels(OUT/'persona_city_final.png');off=pixels(OUT/'diagnostic_emitters_without_real_lights.png')
r={}
for name,region in [('left_facade',(slice(70,500),slice(350,500))),('lit_air_between_buildings',(slice(400,690),slice(950,1150))),('wet_ground',(slice(870,1060),slice(100,1100)))]:
    a=actual[region].mean();d=off[region].mean();r[name]={'with_real_lights_mean':float(a),'emitters_only_mean':float(d),'real_light_contribution':float(a-d)}
assert all(v['real_light_contribution']>.03 for v in r.values()),r
(OUT/'real_light_contribution.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print('REAL_LIGHT_CONTRIBUTION '+json.dumps(r),flush=True)
