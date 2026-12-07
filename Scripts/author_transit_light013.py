"""Save the lift's actual overhead fixture and light before runtime integration."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
import bpy,bmesh
require_master();s=bpy.context.scene
if not s.get('transit013_light'):
    c=bpy.data.collections['LIFT | Transit enclosure 013'];bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);me=bpy.data.meshes.new('Lift overhead fixture');bm.to_mesh(me);bm.free()
    for v in me.vertices:v.co.x*=1;v.co.y*=.3;v.co.z*=.02
    me.materials.append(bpy.data.materials['Casino013 | Paper and lettering']);o=bpy.data.objects.new('Lift transit overhead fixture',me);c.objects.link(o);o.location=(0,0,4.16)
    d=bpy.data.lights.new('Lift transit overhead source','POINT');d.energy=125;d.shadow_soft_size=.12;o=bpy.data.objects.new('Lift transit overhead source',d);c.objects.link(o);o.location=(0,0,3.8);o['unreal_component']='TransitLamp';o['unreal_lumens']=5000
    s['transit013_light']=True;organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
# Keep the authored 125 W source; Unreal's fixed exposure needs this calibrated value.
lamp=bpy.data.objects['Lift transit overhead source']
if lamp.get('unreal_lumens')!=300000:
    lamp['unreal_lumens']=300000
    organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('TRANSIT_LIGHT_SOURCE_OK')
