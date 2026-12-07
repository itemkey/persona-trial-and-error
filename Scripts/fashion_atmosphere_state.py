"""Read-only snapshots used to protect the user's CITY3 geometry and camera."""
import bpy,hashlib,struct,json

def geometry_snapshot(objects):
    result={}
    for o in objects:
        h=hashlib.sha256()
        if o.type=='MESH':
            for v in o.data.vertices:h.update(struct.pack('3f',*v.co))
            for p in o.data.polygons:
                h.update(struct.pack(str(len(p.vertices))+'I',*p.vertices));h.update(struct.pack('I?',p.material_index,p.use_smooth))
            for uv in o.data.uv_layers:
                h.update(uv.name.encode())
                for d in uv.data:h.update(struct.pack('2f',*d.uv))
        result[o.name]={'type':o.type,'matrix_world':[list(row) for row in o.matrix_world],
                        'parent':o.parent.name if o.parent else None,'geometry':h.hexdigest(),
                        'modifiers':[(m.name,m.type) for m in o.modifiers]}
    return json.loads(json.dumps(result))

def camera_snapshot(o):
    d=o.data
    return {'matrix_world':[list(row) for row in o.matrix_world],
            'projection':{k:getattr(d,k) for k in ['type','lens','sensor_width','sensor_height','sensor_fit','shift_x','shift_y','clip_start','clip_end','ortho_scale']},
            'dof':d.dof.use_dof,'constraints':[(c.name,c.type) for c in o.constraints],
            'animation':o.animation_data.action.name if o.animation_data and o.animation_data.action else None}
