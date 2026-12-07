"""Read the opaque sole baseline from every native frame; no editing of source pixels."""
import sys,json,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Artifacts/FashionPlate/python_libs'))
from PIL import Image
files=sorted((ROOT/'blender/Footage/ITEM2/PNG').glob('item2_*.png'))
def one(p):
    with Image.open(p) as im:
        a=im.getchannel('A');mask=a.point(lambda v:255 if v>=128 else 0);box=mask.getbbox()
        return {'frame':int(p.stem.split('_')[-1]),'width':im.width,'height':im.height,'bottom_v':1-box[3]/im.height,'bbox':box}
t=time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,files))
(ROOT/'Artifacts/Item2Grounding/sole_baselines.json').write_text(json.dumps(rows),encoding='utf-8')
print('BASELINES',len(rows),'seconds',time.perf_counter()-t,'v_range',min(r['bottom_v'] for r in rows),max(r['bottom_v'] for r in rows))
