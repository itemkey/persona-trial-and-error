import bpy
car=bpy.data.collections['VEHICLE | Heist sedan']
if not car.get('seat_clearance_revision'):
 for obj in car.all_objects:
  if obj.name.startswith('Seat ') and obj.type=='MESH':obj.location.z-=.15
 car['seat_clearance_revision']=1
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
