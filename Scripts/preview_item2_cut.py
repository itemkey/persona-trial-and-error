import bpy,sys
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'Artifacts/FashionPlate'
s=bpy.context.scene
for f in [120,223]:
    s.frame_set(f);s.render.filepath=str(OUT/f'city_check_{f:03d}.png');bpy.ops.render.render(write_still=True)
