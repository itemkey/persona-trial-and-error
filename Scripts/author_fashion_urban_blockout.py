"""Author the agreed clay-only urban reconstruction. Run manually in background."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,math,json,shutil
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionUrbanBlockout'
OUT.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import box,material,area,collection,original_snapshot
import organize_blender_hierarchy as hierarchy
MASTER=PERSONA_MASTER
s=bpy.data.scenes['Fashion | City'];root=bpy.data.collections['LOCATION | Fashion City']
assert not bpy.data.collections.get('CITY3 | Urban blockout'), 'Use local follow-up corrections.'
bpy.context.window.scene=s;s.frame_set(1)
backup=OUT/'persona_01_before_urban_blockout.blend'
if not backup.exists():shutil.copy2(MASTER,backup)
outside=[o.name for o in bpy.data.objects if o not in set(root.all_objects)]
(OUT/'unrelated_before.json').write_text(json.dumps(original_snapshot(outside),ensure_ascii=False),encoding='utf-8')
archive=collection('ARCHIVE | Fashion rejected portal composition',bpy.data.collections['99 | Архив'])
for name in ['CITY | 01 Composition','CITY | 02 Light and depth']:
    c=bpy.data.collections[name];archive.children.link(c);root.children.unlink(c)
oldcam=s.camera.copy();oldcam.data=s.camera.data.copy();oldcam.name='ARCHIVE | Rejected portal camera'
archive.objects.link(oldcam);oldcam.parent=None;oldcam.animation_data_clear()
oldcam.constraints.clear();oldcam.matrix_world=s.camera.matrix_world.copy()
s.world.use_fake_user=True
arch=collection('CITY3 | Urban blockout',root)
groups={}
for key,label in [('F0','Foreground building'),('A','West multilevel wing'),('B','Central stepped building'),('C','East linked building'),('D','Middle west complex'),('E','Middle east complex'),('F','Distant west district'),('G','Distant east district'),('H','Remote silhouettes'),('GROUND','Continuous ground')]:
    groups[key]=collection('CITY3 | '+key+' '+label,arch)
lights=collection('CITY3 | Clay inspection light',root)
clay=material('CITY3 | Neutral clay',(.38,.38,.38),1)
clay.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
rot=Matrix.Rotation(math.radians(-18),4,'Z');origin=Vector((-12,0,0))
records=[]
def mass(code,label,lo,hi,role='building',world=False):
    name='CITY3 | '+code+' '+label
    mid=Vector([(a+b)/2 for a,b in zip(lo,hi)])
    o=box(name,mid if world else origin+rot@mid,[b-a for a,b in zip(lo,hi)],clay,groups[code])
    if not world:o.rotation_euler.z=math.radians(-18)
    o['urban_group']=code;o['urban_role']=role;o['urban_bounds']=list(lo)+list(hi);o['urban_world_axes']=world
    o['city_solid']=True
    uv=o.data.uv_layers.new(name='UVMap')
    for p in o.data.polygons:
        axis=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=axis]
        for li in p.loop_indices:
            co=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=(co[axes[0]]/4,co[axes[1]]/4)
    records.append({'name':name,'group':code,'role':role,'lo':lo,'hi':hi,'world':world})
    return o
def floors(code,xlo,xhi,ylo,yhi,levels,thickness=1):
    for i,z in enumerate(levels):mass(code,f'Floor {i+1:02}',(xlo,ylo,z),(xhi,yhi,z+thickness),'floor')

# Foreground is a building corner with an exposed three-metre return, not a card.
mass('F0','Near facade',(.60,6,-.6),(70,9,95),'foreground wall',True)
mass('F0','Receding building body',(9,8.5,-.8),(70.5,83,125),'building',True)
mass('F0','Interior floor at 12m',(1.4,7.2,12),(68.5,26,13.3),'floor',True)

# A: a genuine building wing continues out of the left frame. The visible edge
# has occupied volumes, continuous floors and recessed floor-to-floor spaces.
mass('A','West solid wing',(-61,42,-.8),(-35,79,118))
mass('A','Front corner core',(-32,44,-.6),(-28.7,50.7,108),'core')
mass('A','Rear corner core',(-28,57,-.7),(-25.1,64,116),'core')
floors('A',-40,-25,43.6,66,[5.2,11.5,19.4,29.0,42.5],1.1)
mass('A','Recessed lower rooms',(-39,50.9,6.3),(-30.5,64,11.5))
mass('A','Setback middle rooms',(-36,53,20.5),(-28.3,65.5,29))
mass('A','Upper projecting wing',(-38,47.8,30.1),(-29,67.5,42.5))
mass('A','Street side return',(-37,65,-.6),(-33.5,80,95),'core')
# Main left connections join A and B; their levels intentionally do not repeat.
mass('A','High link to B',(-29.8,51,24),(-8.0,55.8,25.65),'bridge')
mass('A','Lower occupied link to B',(-34.8,57.2,8.9),(-8.0,66.8,12.0),'bridge')
mass('A','Lower link back wall',(-32.5,65.2,12.0),(-10,66.4,15.9),'wall')

# B: a stepped corner of a building, assembled at different depths. A narrow
# front core, rear core, adjoining rooms and real floor plates replace the old pillar.
mass('B','Front service core',(-10.1,37,-.7),(-7.4,44,106),'core')
mass('B','Rear circulation core',(-6.9,53,-.7),(-4.3,61,128),'core')
mass('B','West return core',(-12.4,56,-.8),(-9.0,66,101),'core')
floors('B',-12.8,-3.8,42.5,65.5,[7.2,16.5,27.4,41.5],1.25)
mass('B','Lower recessed rooms',(-10.8,52.5,8.45),(-7.2,64,16.5))
mass('B','Middle occupied corner',(-9.6,46.7,17.75),(-5.2,59.8,27.4))
mass('B','Upper west volume',(-12.3,47.4,28.65),(-7.1,63,41.5))
mass('B','Upper east volume',(-7.0,51.2,42.75),(-3.9,64.8,115))
mass('B','Low east walkway',(-6.5,60.4,5.1),(1.8,64.2,6.15),'bridge')
mass('B','Upper link to C',(-8.8,47.1,15.4),(1.8,52.1,16.85),'bridge')
mass('B','Upper link rear parapet',(-7.3,51.1,16.85),(.8,51.9,17.9),'wall')

# C sits mostly beyond the near wall; its stepped left edge and several inner
# floors remain visible in the narrow right-hand city opening.
mass('C','Inner front core',(-1.0,46.3,-.7),(1.7,54.8,112),'core')
mass('C','Inner rear core',(-.1,63,-.8),(3.3,74,135),'core')
mass('C','East solid wing',(9,48,-.8),(36,92,149))
floors('C',-1.5,13,48.1,75.5,[5.1,15.4,26.5,38.7],1.25)
mass('C','Recessed east rooms',(4.4,59,6.35),(12.5,74,15.4))
mass('C','Middle west room',(.8,64,16.65),(8.6,74.5,26.5))
mass('C','Upper adjoining rooms',(1.2,57.3,27.75),(13,76.8,38.7))
mass('C','Long elevated return',(7.5,72.5,26.5),(15,114,29.0),'bridge')
mass('C','Return bearing',(9,105,-.8),(14,116,115),'core')

# D/E: offset urban fabric, with a lower roofline and exposed secondary storeys.
# Local X includes the depth-dependent offset needed for the oblique camera view.
mass('D','West attached wing',(-66,96,-.8),(-57,129,131))
mass('D','Exposed front core',(-54.4,97,-.7),(-51.4,104,120),'core')
mass('D','East rear core',(-44.6,111,-.7),(-41.5,124,141),'core')
floors('D',-59,-40.9,100,126,[6.8,18.4,32.6,48.8],1.4)
mass('D','Setback rooms 1',(-55,112,8.2),(-47.6,125,18.4))
mass('D','Setback rooms 2',(-51,113.3,34),(-42.5,125.6,48.8))
mass('D','Elevated west extension',(-67,116,32.6),(-54,131,36.4),'bridge')
mass('D','Upper connection to E',(-44.2,117,28.4),(-25.8,122.8,30.1),'bridge')
mass('E','West staircase core',(-29.7,100,-.7),(-26.4,111,132),'core')
mass('E','East bearing',(-14.9,110,-.8),(-11.3,125,155),'core')
floors('E',-30.4,-10.5,104.5,126.6,[9.2,22.6,37.0,53.3],1.35)
mass('E','Inner room stack',(-28,115,10.55),(-22.8,125.7,22.6))
mass('E','Upper long rooms',(-25.2,114,38.35),(-12,126,53.3))
mass('E','Bridge bearing behind D',(-29.2,117,-.8),(-25,123,114),'core')
mass('E','Asymmetric lower connection',(-28.5,119,14.2),(-12.5,124.5,15.8),'bridge')

# F/G: another district, with wide roof terraces and intermittent recessed floors.
mass('F','West long building',(-119,162,-.8),(-107,204,157))
mass('F','Middle thin core',(-101.3,169,-.7),(-97.4,181,170),'core')
mass('F','East stepped core',(-87.8,188,-.7),(-83.4,207,191),'core')
floors('F',-109,-82.9,174.3,209,[12.4,30.2,52.0,73.0],1.8)
mass('F','Setback occupied floors',(-106,189,32),(-91,207.8,52))
mass('F','Elevated rear wing',(-104,203,73),(-84,227,82),'bridge')
mass('F','Rear wing support',(-91,213,-.8),(-85,229,184),'core')
mass('G','Near western edge',(-60.5,162,-.7),(-55.8,179,170),'core')
mass('G','Deep eastern edge',(-42,183,-.7),(-37,207,195),'core')
floors('G',-61.3,-36.4,171.7,209,[17.6,39.5,65.3],1.8)
mass('G','Offset occupied body',(-54.9,189,19.4),(-42.9,207.7,39.5))
mass('G','Upper inhabited body',(-57.2,181.4,67.1),(-44,208,101))
mass('G','Long diagonal district link',(-85.5,215,45.0),(-38.7,222,47.2),'bridge')
mass('G','Link east bearing',(-44.7,209,-.7),(-37.3,226,174),'core')
mass('F','Link west bearing',(-89,211,-.7),(-82.3,225,180),'core')

# H: meaningful remote building silhouettes, with gaps showing yet another volume.
for label,xlo,xhi,ylo,yhi,h in [('West silhouette',-203,-189,280,312,225),('West rear edge',-174,-163,302,336,248),('East silhouette',-95,-86,265,301,236),('East rear edge',-74,-62,297,331,259)]:
    mass('H',label,(xlo,ylo,-1),(xhi,yhi,h),'core')
for label,lo,hi in [
    ('West terrace',(-197,297,24),(-168,319,27)),('West upper volume',(-192,308,61),(-170,330,82)),
    ('East terrace',(-93,287,34),(-65,312,36.5)),('East upper volume',(-90,303,91),(-66,326,110)),
    ('Far west body',(-216,336,-1),(-188,366,280)),('Far east body',(-99,343,-1),(-72,377,290))]:
    mass('H',label,lo,hi,'building')

mass('GROUND','Continuous city ground',(-360,-55,-2),(220,430,0),'ground',True)
mass('GROUND','West boundary',(-362,-57,-3),(-358,432,110),'boundary',True)
mass('GROUND','East boundary',(218,-57,-3),(222,432,110),'boundary',True)
mass('GROUND','South boundary',(-358,-57,-3),(218,-53,110),'boundary',True)
mass('GROUND','North boundary',(-362,428,-3),(222,432,300),'boundary',True)

# All saved characters stay independent and selectable but are disabled as a group.
people=bpy.data.collections['FH | Ангелы'];people.hide_render=True
def exclude_people(layer):
    if layer.collection==people:layer.exclude=True
    for c in layer.children:exclude_people(c)
for vl in s.view_layers:exclude_people(vl.layer_collection)
base=bpy.data.objects['FH | Camera composition'];base.location=(0,0,1.65)
base.rotation_euler=Vector((0,1,math.tan(math.radians(8)))).to_track_quat('-Z','Y').to_euler()
base['handheld_strength']=0
s.camera.data.lens=32;s.camera.data.sensor_width=36;s.camera.data.shift_x=0;s.camera.data.shift_y=0
s.camera.data.clip_start=.05;s.camera.data.clip_end=1000;s.camera.data.dof.use_dof=False

# Neutral inspection setup only. No volume, emission, reflections or final atmosphere.
world=bpy.data.worlds.new('CITY3 | Clay inspection world');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.28,.28,.28,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65;s.world=world
key=area('CITY3 | Neutral broad key',(-48,-25,70),(0,65,12),95000,65,65,lights);key.data.color=(1,1,1)
sun_data=bpy.data.lights.new('CITY3 | Neutral directional fill','SUN');sun_data.energy=1.4;sun_data.angle=math.radians(18)
sun=bpy.data.objects.new(sun_data.name,sun_data);lights.objects.link(sun)
sun.rotation_euler=Vector((.35,.65,-1)).to_track_quat('-Z','Y').to_euler()
s.render.engine='BLENDER_EEVEE';s.eevee.use_raytracing=False;s.eevee.taa_render_samples=64
s.render.use_compositing=False;s.render.film_transparent=False
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath='//../Artifacts/FashionUrbanBlockout/clay.png'
s['urban_blockout_status']='CLAY REVIEW: stop before lighting; user review required'
s['urban_reference']='photo_2026-11-10_00-00-45.jpg; three connected building sections and four visible distance bands'
s['purpose']='PERSONA city architecture clay review; no characters, fog, emission or reflections'
analysis={
 'observed':[
  {'feature':'Close right building face','frame_box':[.56,0,1,1]},
  {'feature':'Upper left horizontal connection','frame_box':[.13,.025,.30,.15]},
  {'feature':'Upper right horizontal connection','frame_box':[.40,.17,.56,.30]},
  {'feature':'Lower left projecting volume','frame_box':[.07,.43,.24,.57]},
  {'feature':'Ground strip and receding circulation','frame_box':[0,.74,.56,1]}],
 'interpretation':['Central silhouette reconstructed as adjoining building ends, inset floors and staggered cores, not one pillar.','Hidden floors, bearing walls and rear building continuations are inferred to make a connected physical city.','Distant depth and precise floor count are not recoverable from a single image; visibility and occlusion, not object count, validate those inferred parts.'],
 'review_gate':'Clay comparison and user feedback before atmospheric lighting',
 'buildings':records}
(OUT/'architecture_manifest.json').write_text(json.dumps(analysis,ensure_ascii=False,indent=2),encoding='utf-8')
note=bpy.data.texts.new('Fashion | Urban clay review')
note.write('URBAN RECONSTRUCTION — CLAY REVIEW\nWorking scene: Fashion | City; F12 = neutral clay preview.\nDo not develop final lighting before user review.\nNo characters/fog/emission/reflections. One location-owned clay material.\nA/B/C: connected multilevel buildings. D/E: offset middle district. F/G: distant district. H: remote silhouettes.\nCamera: 32 mm, 1.65 m; reusable handheld retained, currently locked.\nRejected portal architecture remains in the common archive.\nObservation vs interpretation: see architecture_manifest.json in Artifacts/FashionUrbanBlockout.\n')
t=bpy.data.texts.new('Fashion | Urban blockout source.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(MASTER));print('URBAN_BLOCKOUT_SAVED '+str(len(records)),flush=True)
