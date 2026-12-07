"""Reopen-master check for the terminal, its support and usable lift clearance."""
import bpy,bmesh,runpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.work/HubTerminal';OUT.mkdir(parents=True,exist_ok=True)
report=runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']()
hub=bpy.data.scenes['01 | HUB'];bpy.context.window.scene=hub
def enable(layer):
    layer.exclude=False
    for child in layer.children:enable(child)
enable(bpy.context.view_layer.layer_collection);bpy.context.view_layer.update()
controls=bpy.data.collections['HUB.04 | Trial terminal']
assert not any(o.type=='FONT' and 'ВЫБРАТЬ' in o.data.body for o in controls.objects)
assert {o.get('lift_control') for o in controls.objects if o.type!='EMPTY'}=={'terminal','depart','return'}
for o in controls.objects:
    if o.type=='EMPTY':continue
    assert all(mat is not None for mat in o.data.materials),o.name
    if o.type=='MESH':
        # Closed, outward-facing solids with positive scale; text is intentionally planar.
        assert all(v>0 for v in o.scale),o.name
        bm=bmesh.new();bm.from_mesh(o.data);assert bm.calc_volume(signed=True)>0,o.name;bm.free()
        for v in o.bound_box:
            pt=o.matrix_world@Vector(v)
            if o['lift_control']=='terminal':assert pt.x< -3.92 and pt.y>3.6 and -.00001<=pt.z<1.9,(o.name,pt)
            else:assert abs(pt.x)<2.85 and abs(pt.y)<2.85 and 0<=pt.z<1.4,(o.name,pt)
    if o.type=='FONT':assert o.data.font.packed_file,o.name
assert bpy.data.objects['H01 · HUB lift control column'].location.z>0
qa=bpy.data.scenes.new('QA Hub terminal (unsaved)')
qa.collection.children.link(controls)
neighbours=bpy.data.collections.new('QA control support (unsaved)');qa.collection.children.link(neighbours)
for o in bpy.data.collections['HUB.01 | Centre lift'].objects:
    if 'control' in o.name:neighbours.objects.link(o)
audit=runpy.run_path(str(ROOT/'Scripts/audit_blender_surfaces.py'))['audit'](qa,True,distance=.001)
assert not audit['candidates'],audit['candidates']
report['terminal_surfaces']=audit;report['clearance']='Terminal on floor at the near-right corner, clear of the well and front boarding route.'
(OUT/'source-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
bpy.context.window.scene=hub
c=hub.camera;c.location=(-1.8,10,1.59);c.rotation_euler=(Vector((0,0,.2))-c.location).to_track_quat('-Z','Y').to_euler();c.data.lens=18;c.data.clip_end=300
hub.render.engine='CYCLES';hub.cycles.samples=16;hub.cycles.use_denoising=True
hub.render.resolution_x=960;hub.render.resolution_y=640;hub.render.resolution_percentage=100;hub.render.filepath=str(OUT/'source-terminal.png')
bpy.ops.render.render(write_still=True)
print('PERSONA_HUB_TERMINAL_SOURCE_OK')
