"""Extend the saved sedan's wheelbase and overhangs in its canonical Blender source."""
from pathlib import Path
import shutil
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from persona_paths import check_master, require_master


def longitudinal_offset(x):
    distance = abs(x)
    def ramp(start, end):
        return min(1.0, max(0.0, (distance - start) / (end - start)))

    # Translate each complete arch and its round wheel together. Add the rest
    # of the overhang ahead of and behind the arches, before the lamp clusters.
    axle_offset = 0.12 * ramp(0.72, 0.964)
    overhang = (0.22 if x > 0 else 0.14) * ramp(1.80, 2.08)
    return (axle_offset + overhang) * (1 if x > 0 else -1)


def move_arch_bones(rig):
    scene = bpy.context.scene
    layer = bpy.context.view_layer
    original_active = layer.objects.active
    selected = list(bpy.context.selected_objects)
    # The rig can be excluded in the Fashion layer and shares its datablock
    # with a library copy. Edit an independent armature through a temporary object.
    data = rig.data.copy()
    edit = bpy.data.objects.new('Sedan axle edit', data)
    scene.collection.objects.link(edit)
    bpy.ops.object.select_all(action='DESELECT')
    edit.select_set(True)
    layer.objects.active = edit
    bpy.ops.object.mode_set(mode='EDIT')
    for bone in data.edit_bones:
        if bone.name.startswith('Wheel_'):
            offset = longitudinal_offset(bone.head.x)
            bone.head.x += offset
            bone.tail.x += offset
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.data = data
    bpy.data.objects.remove(edit, do_unlink=True)
    for obj in selected:
        obj.select_set(True)
    layer.objects.active = original_active


master = require_master()
opened = master.stat().st_mtime_ns
car = bpy.data.collections['VEHICLE | Heist sedan']
assert car.get('reference_sedan') in (4, 5)
if car['reference_sedan'] == 4:
    backup = master.parent / 'Backups' / f'before_long_sedan_{opened}.blend'
    if not backup.exists():
        shutil.copy2(master, backup)
    for obj in car.all_objects:
        part = obj.get('vehicle_part', '')
        if obj.get('vehicle_marker') == 'Cargo':
            obj.location.x += longitudinal_offset(obj.location.x)
        if not (part in ('Body', 'Trunk') or part.startswith(('Door_', 'Wheel_'))):
            continue
        if obj.name == 'Sedan | Seats and driver instruments':
            continue
        assert obj.parent is None and obj.data.users == 1
        assert obj.rotation_euler.to_matrix().is_identity and tuple(obj.scale) == (1, 1, 1)
        pivot = obj.location.x
        shift = longitudinal_offset(pivot)
        if not part.startswith('Wheel_'):
            for vertex in obj.data.vertices:
                vertex.co.x += longitudinal_offset(vertex.co.x + pivot) - shift
            obj.data.update()
        obj.location.x += shift
    move_arch_bones(bpy.data.objects['HeistCar Rig'])
    car['reference_sedan'] = 5
    check_master()
    assert master.stat().st_mtime_ns == opened, 'Reopen the updated master before applying'
    bpy.ops.wm.save_as_mainfile(filepath=str(master))

for obj in car.all_objects:
    part = obj.get('vehicle_part', '')
    if part.startswith('Wheel_'):
        bone = bpy.data.objects['HeistCar Rig'].data.bones[part]
        assert abs(abs(obj.location.x) - 1.50) < 0.0001
        assert (obj.location - bone.head_local).length < 0.0001
xs = [v.co.x + o.location.x for o in car.all_objects if o.get('vehicle_part') for v in o.data.vertices]
assert 5.16 < max(xs) - min(xs) < 5.19 and max(map(abs, xs)) < 2.80
print('LONG_SEDAN_OK', round(max(xs) - min(xs), 3), round(2.8 - max(xs), 3), round(min(xs) + 2.8, 3))
