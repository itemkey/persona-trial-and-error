"""Authored roulette colours and cell boundaries, then export this one prop."""
import sys,math,hashlib,ast,json,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,bmesh
from mathutils import Vector,Matrix
from persona_paths import require_master,MASTER,organize_master
require_master();ROOT=Path(__file__).resolve().parents[1];s=bpy.context.scene
g=bpy.data.collections['Casino tableplay RouletteLayout']
if not s.get('tableplay014_roulette_colours'):
    stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
    def mat(name,color):
        m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=m.diffuse_color;p.inputs['Roughness'].default_value=.9;return m
    red=mat('Tableplay014 | Roulette red',(.24,.018,.023));black=mat('Tableplay014 | Roulette black',(.009,.011,.012));green=mat('Tableplay014 | Roulette zero',(.018,.07,.045));white=bpy.data.materials['Tableplay | Off white']
    def box(name,at,size,m):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);d=bpy.data.meshes.new(name);bm.to_mesh(d);bm.free()
        for v in d.vertices:
            for i in range(3):v.co[i]*=size[i]
        d.materials.append(m);o=bpy.data.objects.new(name,d);g.objects.link(o);o.location=at
    for o in list(g.objects):
        if o.type=='FONT':o.location.z+=.0032
        if o.name=='Roulette felt':
            for v in o.data.vertices:v.co.x*=1.04/.95
    box('Roulette white cell grid',(-.055,0,.0013),(.901,.306,.0008),white)
    reds={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
    for n in range(37):
        x=-.40+(n-1)//3*.069 if n else -.47;y=(1-(n-1)%3)*.10 if n else 0
        box('Roulette cell %02d'%n,(x,y,.002),(.065 if not n else .064,.096 if n else .300,.0008),green if not n else red if n in reds else black)
    for i in range(4):box('Roulette outside bet field '+str(i),(-.30+i*.19,-.19,.002),(.18,.08,.0008),red if i==0 else black)
    old=bpy.data.collections.get('Roulette physical betting layout')
    if old:
        for o in list(old.objects):o['source_only']=True;o.hide_render=True
    c=bpy.data.collections.new('Roulette coloured layout 014');bpy.data.collections['D09 | Physical table play 014'].children.link(c)
    for src in list(g.objects):
        o=src.copy();o.data=src.data.copy();c.objects.link(o);o.location=src.location+Vector((-3.1,9.3,.8215));o['casino_dynamic']=True
        for i,m in enumerate(list(o.data.materials)):o.data.materials[i]=m.copy()
    s['tableplay014_roulette_colours']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp;bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
if not s.get('tableplay014_roulette_rows'):
    stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
    for collection,origin_y in [(g,0),(bpy.data.collections['Roulette coloured layout 014'],9.3)]:
        for o in list(collection.objects):
            match=re.match(r'Roulette (?:number|cell) (\d+)',o.name)
            if match and 1<=int(match.group(1))<=36:o.location.y=2*origin_y-o.location.y
    s['tableplay014_roulette_rows']=True;organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp;bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
# This export is read-only with respect to the saved master.
def activate(l,inside=False):
    own=l.collection.name=='CASINO | Gameplay resources 013';sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update()
OUT=ROOT/'SourceArt/Casino013';DATA=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest()
TEMP=bpy.data.collections.new('Roulette export temporary');bpy.data.collections['11 | Техническое'].children.link(TEMP)
def enable(l):
    if l.collection==TEMP:l.exclude=False;return True
    found=[enable(c) for c in l.children]
    if any(found):l.exclude=False
    return any(found)
enable(bpy.context.view_layer.layer_collection)
source=(ROOT/'Scripts/export_progression.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='export');code=ast.get_source_segment(source,node)
exec(compile(code,'<single roulette FBX>','exec'),globals());export('SM_RouletteLayout',list(g.objects),Vector())
for key in DATA['meshes']['SM_RouletteLayout']['materials']:
    m=bpy.data.materials[key];p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.use_nodes else None
    DATA['materials'][key]['roughness']=float(p.inputs['Roughness'].default_value) if p else float(m.roughness)
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8');print('ROULETTE014_COLOURS_SAVED_AND_EXPORTED')
