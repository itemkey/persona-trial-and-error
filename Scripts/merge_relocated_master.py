"""One-time lossless relocation archive, plus the two verified road corrections.

Keeps the canonical single scene and current author art. No orphan cleanup.
Run against the external master with --background --disable-autoexec.
"""
from pathlib import Path
import bpy,json,shutil,hashlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import MASTER,BLENDER_PROJECT,REPO,require_master,check_master

require_master()
OLD=REPO/'blender/persona_01.blend'
ARCHIVE='ARCHIVE | Repository master before relocation 2026-12-03'
OUT=BLENDER_PROJECT/'Artifacts/Relocation_2026-12-03'
OUT.mkdir(parents=True,exist_ok=True)
BACK=BLENDER_PROJECT/'Backups'
BACK.mkdir(exist_ok=True)

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

for path,label in [(MASTER,'external'),(OLD,'repository')]:
    target=BACK/f'persona_01.before_relocation_{label}_2026-12-03.blend'
    if not target.exists():shutil.copy2(path,target)

current={o.name:o for o in bpy.data.objects}
before={n:tuple(float(x) for row in o.matrix_world for x in row) for n,o in current.items()}
report={'old_sha256':sha(OLD),'external_before_sha256':sha(MASTER)}
if ARCHIVE not in bpy.data.collections:
    # One permanent source milestone preserves every old datablock, including
    # unused library animations/materials. Future edits do not create copies.
    with bpy.data.libraries.load(str(OLD),link=False) as (src,dst):
        names=tuple(src.objects)
        dst.collections=['PERSONA | PROJECT']
        dst.objects=list(names)
        for kind in ['meshes','curves','armatures','actions','materials','images','node_groups','worlds','cameras','lights','texts','sounds','fonts','lattices']:
            if hasattr(src,kind):setattr(dst,kind,list(getattr(src,kind)))
    old_objects=dict(zip(names,dst.objects))
    old_root=dst.collections[0]
    old_root.name=ARCHIVE
    old_root['source_sha256']=report['old_sha256']
    old_root['source_file']=str(OLD)
    old_root['purpose']='Lossless pre-relocation source archive; excluded from normal view/render'
    archive=bpy.data.collections['99 | Архив']
    archive.children.link(old_root)
    for kind in ['meshes','curves','armatures','actions','materials','images','node_groups','worlds','cameras','lights','texts','sounds','fonts','lattices']:
        for block in getattr(dst,kind,[]):
            if block:block.use_fake_user=True
    for name in ['Road verge continuous','Road verge continuous.001']:
        target=current.get(name);source=old_objects.get(name)
        assert target and source and target.type=='MESH'
        materials=[s.material for s in target.material_slots]
        target.data=source.data.copy()
        target.data.name='Current junction kerbs | '+name
        target.data.materials.clear()
        for mat in materials:target.data.materials.append(mat)
    old_root['objects_preserved']=len(old_objects)
    report['archived_objects']=len(old_objects)
else:
    report['already_archived']=True

# Appended relative media may still point at the old project. Reuse an existing
# identical external file, otherwise copy the dependency without deleting it.
media=[]
for image in bpy.data.images:
    if image.packed_file or not image.filepath or image.source not in {'FILE','MOVIE','SEQUENCE'}:continue
    path=Path(bpy.path.abspath(image.filepath)).resolve()
    try:relative=path.relative_to((REPO/'blender').resolve())
    except ValueError:continue
    dest=BLENDER_PROJECT/relative
    if not dest.exists() and path.is_file():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
    if dest.exists() and path.exists() and sha(dest)==sha(path):
        image.filepath=bpy.path.relpath(str(dest),start=str(BLENDER_PROJECT));media.append(str(relative))
    else:raise RuntimeError('Unresolved relocation media: '+str(path))
report['media_rebased']=media
canonical=bpy.data.scenes['00 | PERSONA']
extra_scenes=[s for s in bpy.data.scenes if s!=canonical]
if extra_scenes:
    settings=[]
    for scene in extra_scenes:
        settings.append({'name':scene.name,'world':scene.world.name if scene.world else None,'camera':scene.camera.name if scene.camera else None,'start':scene.frame_start,'end':scene.frame_end,'fps':scene.render.fps,'fps_base':scene.render.fps_base,'resolution':[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage]})
    text=bpy.data.texts.new('PERSONA | Repository scene settings before relocation.json');text.write(json.dumps(settings,ensure_ascii=False,indent=2));text.use_fake_user=True
    for tree in bpy.data.node_groups:
        for node in tree.nodes:
            if hasattr(node,'scene') and node.scene in extra_scenes:node.scene=canonical
    for scene in extra_scenes:bpy.data.scenes.remove(scene)
assert len(bpy.data.scenes)==1
assert all(n in bpy.data.objects and tuple(float(x) for row in bpy.data.objects[n].matrix_world for x in row)==m for n,m in before.items())
report['hierarchy']=check_master()
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
report['external_after_sha256']=sha(MASTER)
(OUT/'merge.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('PERSONA_MASTER_RELOCATION_SAVED '+json.dumps({'objects':len(bpy.data.objects),'scenes':len(bpy.data.scenes),'sha256':report['external_after_sha256']}))
