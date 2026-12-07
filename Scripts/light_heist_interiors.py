"""Master-authored neutral ambient pixels and functional wagon luminaires."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,bmesh,runpy,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];scene=bpy.data.scenes['06 | Train Heist'];bpy.context.window.scene=scene
def enable(layer):
 layer.exclude=False
 for child in layer.children:enable(child)
enable(bpy.context.view_layer.layer_collection);scene.frame_set(5401);bpy.context.view_layer.update()
root=bpy.data.collections['LOCATION | 06 Train Heist'];train=bpy.data.objects['Train moving root']
if not root.get('interior_lighting_revision'):
 lamps=bpy.data.collections.new('T06 | Interior lighting');root.children.link(lamps)
 for i in range(5):
  x=-14-i*13;bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);mesh=bpy.data.meshes.new('Wagon light panel');bm.to_mesh(mesh);bm.free();mesh.materials.append(bpy.data.materials['M_Heist_Lamp'])
  panel=bpy.data.objects.new('Wagon light panel '+str(i),mesh);lamps.objects.link(panel);panel.parent=train;panel.location=(x,0,3.59);panel.scale=(1.2,.5,.04)
  data=bpy.data.lights.new('Wagon luminaire '+str(i),'POINT');data.energy=800;data.shadow_soft_size=.2;obj=bpy.data.objects.new('Wagon luminaire '+str(i),data);lamps.objects.link(obj);obj.parent=train;obj.location=(x,0,3.39);obj['unreal_radius']=1000
 for obj in root.all_objects:
  if obj.type=='FONT' and obj.parent and obj.parent.get('heist_role')=='TrainBox':
   side=1 if obj.parent.location.y<0 else -1;obj.location.y=.367*side;obj.rotation_euler=(math.pi/2,0,math.pi if side>0 else 0)
 root['interior_lighting_revision']=1
image=bpy.data.images.get('Heist neutral ambient')
if not image:
 image=bpy.data.images.new('Heist neutral ambient',width=64,height=32,float_buffer=True);image.colorspace_settings.name='Non-Color';image.pixels[:]=[.14,.14,.14,1]*2048;image.file_format='HDR';image.filepath_raw='//../SourceArt/Heists/T_HeistAmbient.hdr';image['unreal_package']='/Game/Persona/Heists/T_HeistAmbient';image['channel_usage']='Linear RGB neutral environment; alpha unused';image.use_fake_user=True;image.pack()
ns=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'));ns['organize']();ns['check']();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER));print('HEIST_INTERIOR_LIGHTS_SAVED')
