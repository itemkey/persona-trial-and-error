"""Readable station names, attached to small physical stands behind each dealer."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from persona_paths import require_master,MASTER,organize_master
require_master();s=bpy.context.scene
if not s.get('casino014_station_signs'):
    root=bpy.data.collections['D09 | Casino 014 floor and signs']
    font=bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf',check_existing=True);font.pack()
    dark=bpy.data.materials.new('Casino014 | Sign charcoal');dark.diffuse_color=(.012,.014,.016,1);dark.use_nodes=True
    dark.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=dark.diffuse_color
    paper=bpy.data.materials['Casino014 | Warm paper']
    for r in s['casino014_layout']:
        kind=r['kind'];x,y,z=r['position'];title={'Cards':'ПОКЕР','Blackjack':'БЛЭКДЖЕК','Dice':'КОСТИ','Roulette':'РУЛЕТКА','Russian':'РУССКАЯ РУЛЕТКА'}[kind]
        width=2.1 if kind=='Russian' else 1.65
        for label,at,size in [('post',(x,y+1.53,.92),(.04,.04,1.84)),('board',(x,y+1.53,1.93),(width,.045,.30))]:
            bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);d=bpy.data.meshes.new(kind+'014 sign '+label);bm.to_mesh(d);bm.free()
            for v in d.vertices:
                for i in range(3):v.co[i]*=size[i]
            d.materials.append(dark);o=bpy.data.objects.new(d.name,d);root.objects.link(o);o.location=at;o['unreal_no_collision']=True
        d=bpy.data.curves.new(kind+'014 upright title','FONT');d.body=title;d.font=font;d.size=.14;d.align_x='CENTER';d.align_y='CENTER';d.materials.append(paper)
        o=bpy.data.objects.new(d.name,d);root.objects.link(o);o.location=(x,y+1.501,1.93);o.rotation_euler=(math.pi/2,0,0);o['unreal_no_collision']=True
    # These are independent source people; do not recolour the library character.
    for group in ['D09 | Animated dealers 013','D09 | Cashier 013']:
        for c in bpy.data.collections[group].children:
            if c.name.startswith('Casino014'):
                for o in c.objects:
                    if o.type=='MESH':
                        for i in range(len(o.data.materials)):o.data.materials[i]=dark
    s['casino014_station_signs']=True;organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASINO014_STATION_SIGNS_SAVED')
