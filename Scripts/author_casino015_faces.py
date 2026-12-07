"""Readable physical card faces; keep the betting area free of engraved titles."""
import sys,math,json,ast,hashlib,shutil,time
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
require_master();ROOT=Path(__file__).resolve().parents[1];s=bpy.context.scene;stamp=hashlib.sha256(MASTER.read_bytes()).hexdigest()
shutil.copy2(MASTER,MASTER.parent/'Backups'/('persona_before_casino015_faces_'+time.strftime('%Y%m%d_%H%M%S')+'.blend'))
for card in range(52):
    g=bpy.data.collections['Casino Card %02d'%card];rank=card%13+2;word=str(rank) if rank<=10 else {11:'J',12:'Q',13:'K',14:'A'}[rank];suit=['♠','♥','♦','♣'][card//13]
    centre=next(o for o in g.objects if o.name=='Card014 %02d centre'%card);centre.data=centre.data.copy();centre.data.body=word+'\n'+suit;centre.data.size=.029
    for o in g.objects:
        if o.name.startswith('Card014 %02d index'%card):o.data=o.data.copy();o.data.size=.016
for kind in ['Cards','Blackjack','Dice','Roulette','Russian']:
    o=bpy.data.objects[kind+'014 name'];o['source_only']=True;o.hide_render=True
organize_master();assert hashlib.sha256(MASTER.read_bytes()).hexdigest()==stamp,'Master changed externally';bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
OUT=ROOT/'SourceArt/Casino013';DATA=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));DATA['source_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest();DATA['hide_table_label_meshes']=['SM_Casino_13_Decor']
def activate(l,inside=False):
    own=l.collection.name=='CASINO | Gameplay resources 013';sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection);TEMP=bpy.data.collections.new('Casino015 cards export transient');bpy.data.collections['11 | Техническое'].children.link(TEMP)
def enable(l):
    if l.collection==TEMP:l.exclude=False;return True
    sub=[enable(c) for c in l.children]
    if any(sub):l.exclude=False
    return any(sub)
enable(bpy.context.view_layer.layer_collection);s.frame_set(1);bpy.context.view_layer.update()
text=(ROOT/'Scripts/export_progression.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='export');exec(compile(ast.get_source_segment(text,node),'<source physical faces export>','exec'),globals())
for card in range(52):
    g=bpy.data.collections['Casino Card %02d'%card];export('SM_Card_%02d'%card,list(g.objects),Vector(g['export_origin']))
(OUT/'manifest.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf-8');print('CASINO015_READABLE_FACES_SAVED_EXPORTED')
