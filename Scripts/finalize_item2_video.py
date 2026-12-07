"""Tag the delivery explicitly as Rec.709 and retain a still from the actual final frames."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import sys,json,subprocess,shutil,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';sys.path.insert(0,str(OUT/'python_libs'))
import imageio_ffmpeg
frames=OUT/'Rendered';assert len(list(frames.glob('city_*.png')))==573
ff=imageio_ffmpeg.get_ffmpeg_exe();temp=OUT/'PERSONA_ITEM2_rec709.mp4'
subprocess.run([ff,'-y','-hide_banner','-loglevel','warning','-framerate','30000/1001','-start_number','1','-i',str(frames/'city_%05d.png'),'-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(temp)],check=True)
temp.replace(OUT/'PERSONA_ITEM2.mp4');shutil.copy2(frames/'city_00223.png',OUT/'persona_item2.png')
original=json.loads((OUT/'master_render_hash.json').read_text(encoding='utf-8-sig'))['Hash'].lower()
current=hashlib.sha256((PERSONA_MASTER).read_bytes()).hexdigest()
report={'master_unchanged_during_render':original==current,'master_sha256':current,'video_frames':573,'fps':'30000/1001','duration_seconds':19.1191,'size':[1920,1080],'video_color':'Rec.709 limited, H.264 CRF 16','native_source':[2160,3840],'still_frame':223}
(OUT/'delivery.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
