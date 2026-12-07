"""Place the approved ITEM2 cutout in the saved city, without altering author architecture."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json,shutil
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';MASTER=PERSONA_MASTER
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;assert s.name=='Fashion | City';s.frame_set(1);bpy.context.view_layer.update()
b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
assert camera_snapshot(s.camera)==b['camera']
backup=OUT/'persona_01_before_item2.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
col=bpy.data.collections.get('FH | ITEM2 filmed character')
if col is None:
    col=bpy.data.collections.new('FH | ITEM2 filmed character');bpy.data.collections['LOCATION | Fashion City'].children.link(col)
assert not col.objects, 'Plate already exists: use a targeted revision instead.'
cam=s.camera;right=Vector((cam.matrix_world[0][0],cam.matrix_world[1][0],0)).normalized();forward=Vector((-right.y,right.x,0))
H=2.9;W=H*2160/3840
origin=cam.matrix_world.translation+forward*1.65+right*.85;origin.z=-H*(1-3595/3840)+.012
verts=[origin-right*W/2,origin+right*W/2,origin+right*W/2+Vector((0,0,H)),origin-right*W/2+Vector((0,0,H))]
mesh=bpy.data.meshes.new('FH ITEM2 | Upright alpha card mesh');mesh.from_pydata([tuple(v) for v in verts],[],[(0,1,2,3)]);mesh.update()
uv=mesh.uv_layers.new(name='Native footage UV')
for i,co in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=co
o=bpy.data.objects.new('FH ITEM2 | Filmed character — right foreground',mesh);col.objects.link(o)
o['source_project']='E:/ae/item2/item2_3_cutout_stable.aep';o['footage_resolution']='2160 x 3840 native, 8-bit lossless RGBA';o['placement']='Right foreground, original HUB Room camera framing; upright card with grounded source soles.'
o['reference']='photo_2026-11-10_00-00-45.jpg';o['source_frames']=573
im=bpy.data.images.load(str(ROOT/'blender/Footage/ITEM2/PNG/item2_00001.png'),check_existing=False);im.name='FH ITEM2 | Full-resolution RGBA sequence';im.source='SEQUENCE';im.alpha_mode='STRAIGHT';im.colorspace_settings.name='sRGB';im.filepath='//Footage/ITEM2/PNG/item2_00001.png'
mat=bpy.data.materials.new('FH ITEM2 | Integrated filmed wardrobe');mat.use_nodes=True;mat.surface_render_method='DITHERED';mat.use_backface_culling=False
if hasattr(mat,'use_transparent_shadow'):mat.use_transparent_shadow=True
nt=mat.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');out.location=(700,0)
tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Native RGBA · 573 frames';tex.label='2160×3840 • Straight alpha • 29.97 fps';tex.image=im;tex.interpolation='Linear';tex.extension='CLIP';tex.location=(-700,80)
tex.image_user.frame_start=1;tex.image_user.frame_duration=573;tex.image_user.frame_offset=0;tex.image_user.use_auto_refresh=True;tex.image_user.use_cyclic=False
hsv=nt.nodes.new('ShaderNodeHueSaturation');hsv.name='Wardrobe saturation';hsv.inputs['Saturation'].default_value=.65;hsv.location=(-430,100);nt.links.new(tex.outputs['Color'],hsv.inputs['Color'])
tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.name='Cold city spill';tint.inputs[0].default_value=.35;tint.inputs[2].default_value=(.72,.84,1,1);tint.location=(-180,100);nt.links.new(hsv.outputs[0],tint.inputs[1])
bs=nt.nodes.new('ShaderNodeBsdfPrincipled');bs.name='Footage and city light';bs.location=(80,100);bs.inputs['Roughness'].default_value=.84;bs.inputs['Specular IOR Level'].default_value=.12
nt.links.new(tint.outputs[0],bs.inputs['Base Color']);nt.links.new(tint.outputs[0],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.45;nt.links.new(tex.outputs['Alpha'],bs.inputs['Alpha']);nt.links.new(bs.outputs[0],out.inputs['Surface']);mesh.materials.append(mat)
poster=bpy.data.images.load(str(ROOT/'blender/Footage/ITEM2/PNG/item2_00001.png'),check_existing=False);poster.name='FH ITEM2 | Packed source poster';poster.alpha_mode='STRAIGHT';poster.pack();poster.use_fake_user=True
s.render.fps=30;s.render.fps_base=1.001;s.frame_start=1;s.frame_end=573;s.frame_set(1)
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.filepath='//../Artifacts/FashionPlate/persona_item2.png'
readme=bpy.data.texts.new('READ ME | ITEM2 filmed character');readme.use_module=False
readme.write('ITEM2 character\nNative 2160x3840 lossless straight-alpha sequence, 573 frames at 30000/1001 fps.\nThe two approved AE edits and stable mattes are retained.\nFootage: //Footage/ITEM2/PNG/item2_00001.png through item2_00573.png.\nKeep the Footage folder with persona_01.blend; Blender cannot pack a whole image sequence as one image. A full-resolution poster is packed for inspection.\nEdit: LOCATION | Fashion City > FH | ITEM2 filmed character.\nMaterial nodes expose saturation, cold spill, emission floor and real diffuse lighting. No automatic scripts or handlers.\nCamera and architecture preserved.\n')
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('ITEM2_MASTER_SAVED',flush=True)
bpy.ops.render.render(write_still=True);print('ITEM2_PREVIEW_RENDERED',flush=True)
