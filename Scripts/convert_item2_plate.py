"""Lossless full-resolution AE TIFF RGBA -> portable straight-alpha PNG sequence."""
import sys,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';sys.path.insert(0,str(OUT/'python_libs'))
import tifffile,numpy as np
from PIL import Image
src=ROOT/'blender/Footage/ITEM2/rgba';dst=src.parent/'PNG';dst.mkdir(exist_ok=True)
report=[]
indices=[int(x)-1 for x in sys.argv[sys.argv.index('--samples')+1].split(',')] if '--samples' in sys.argv else range(573)
for i in indices:
    p=src/f'item2_{1873306+i}.tif';target=dst/f'item2_{i+1:05d}.png'
    if target.exists() and i%30!=0 and i not in [221,222,572]:
        try:
            with Image.open(target) as check:check.verify()
            continue
        except Exception:pass
    while not p.exists() or p.stat().st_size<33177000:time.sleep(1)
    # AE writes uncompressed rows before completing the IFD; retry until the file can be decoded.
    while True:
        try:a=tifffile.imread(p);assert a.shape==(3840,2160,4);break
        except Exception:time.sleep(1)
    # TIFF template is black-premultiplied. Convert gamma-encoded channels once, before Blender sRGB decoding.
    alpha=a[:,:,3];den=np.maximum(alpha.astype(np.float32),1)
    rgb=np.clip(np.rint(a[:,:,:3].astype(np.float32)*255/den[:,:,None]),0,255).astype(np.uint8)
    a[:,:,:3]=rgb;a[alpha==0,:3]=0
    tmp=target.with_suffix('.png.part');Image.fromarray(a).save(tmp,format='PNG',compress_level=1);tmp.replace(target)
    if i%30==0 or i in [221,222,572]:
        yy,xx=np.where(alpha>127);report.append({'frame':i+1,'bbox':[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())]})
        print('PNG_READY',i+1,flush=True)
    if i in [0,221,222,572]:
        preview=Image.fromarray(a);preview.thumbnail((540,960));preview.save(OUT/f'plate_alpha_{i+1:03d}.png')
if '--samples' not in sys.argv:(OUT/'plate_source.json').write_text(json.dumps({'native_resolution':[2160,3840],'fps_num':30000,'fps_den':1001,'frames':573,'alpha':'STRAIGHT','ae_project':'E:/ae/item2/item2_3_cutout_stable.aep','sample_bounds':report},indent=2),encoding='utf-8')
print('CONVERSION_COMPLETE',flush=True)
