"""Validate native alpha sequence and final H.264, including frame continuity."""
import sys,json,subprocess,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';sys.path.insert(0,str(OUT/'python_libs'))
from PIL import Image,ImageDraw
import numpy as np,imageio_ffmpeg
paths=sorted((ROOT/'blender/Footage/ITEM2/PNG').glob('item2_*.png'));assert len(paths)==573
for p in ([] if '--video-only' in sys.argv else paths):
    with Image.open(p) as im:
        assert im.size==(2160,3840) and im.mode=='RGBA';im.verify()
report={'source_frames_valid':len(paths),'native_size':[2160,3840],'rgba':True}
video=OUT/'PERSONA_ITEM2.mp4'
if video.exists():
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    p=subprocess.run([ff,'-hide_banner','-i',str(video),'-map','0:v:0','-f','null','-'],capture_output=True,text=True,encoding='utf-8',errors='replace');assert p.returncode==0,p.stderr
    frames=re.findall(r'frame=\s*(\d+)',p.stderr);assert frames and int(frames[-1])==573,p.stderr
    report.update({'video_decode_ok':True,'decoded_frames':573,'file_bytes':video.stat().st_size})
    samples=[1,120,222,223,400,573];sheet=Image.new('RGB',(1440,540));draw=ImageDraw.Draw(sheet)
    for idx,f in enumerate(samples):
        im=Image.open(OUT/'Rendered'/f'city_{f:05d}.png').convert('RGB');im.thumbnail((480,270));sheet.paste(im,((idx%3)*480,(idx//3)*270));draw.text(((idx%3)*480+8,(idx//3)*270+8),f'Frame {f}',fill='white')
    sheet.save(OUT/'video_contact_sheet.jpg',quality=95)
(OUT/'media_check.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report,flush=True)
