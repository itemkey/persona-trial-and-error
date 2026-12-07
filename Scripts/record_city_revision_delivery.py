"""Update master notes after the darker city, walking and material verification."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphereV2'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City']
bench=json.loads((OUT/'benchmark.json').read_text(encoding='utf-8'))
video=json.loads((OUT/'stability.json').read_text(encoding='utf-8'))
clip=bpy.data.movieclips.load(str(OUT/'persona_city_walking.mp4'))
decoded={'size':list(clip.size),'frames':clip.frame_duration,'fps':clip.fps}
assert decoded['size']==[1920,1080] and decoded['frames']==video['frames'] and abs(decoded['fps']-30)<.01
bpy.data.movieclips.remove(clip);video['decoded_video']=decoded
(OUT/'stability.json').write_text(json.dumps(video,indent=2),encoding='utf-8')
s['render_measured_warm_seconds']=bench['warm_average_s'];s['render_measured_video_seconds']=video['wall_average_s']
s['render_budget']='RTX 3090, 1920x1080: %.2f s/frame warm PNG; %.2f s/frame encoded walking test; estimated %.1f min / 600 frames.'%(bench['warm_average_s'],video['wall_average_s'],video['estimated_600_frames_minutes'])
text='''PERSONA — CITY3, ОБНОВЛЁННЫЙ СВЕТ И ХОДЯЩИЕ АНГЕЛЫ
Рабочая сцена: Fashion | City.
Камера CITY3 | Main camera — HUB Room view: точная независимая копия
HUB.01 | Room, 20 мм, 1920×1080. Камера и авторская архитектура не изменялись.
Стартовая общая сцена остаётся 00 | PERSONA по правилам проекта.

Семь исходных независимых Ангелов снова включены в FH | Ангелы.
Записанные циклы ходьбы, меши и риги сохранены; изменены только маршруты
Path в свободных видимых проходах. Записанные высоты стоп оставлены;
проверено 6 мм до земли и отсутствие препятствий на маршрутах.
Диапазон постановки 1–600, 30 fps. Камера неподвижна.

Воздух темнее прежнего. Четыре основных Area соответствуют City Lighters.
Два вспомогательных луча из тех же светящихся областей работают только
с объёмом как быстрая стилизованная имитация рассеяния; поверхности
сохраняют тени основных источников. Surface-only sky return ослаблен.
Всего 7 источников. Один объём, без самосвечения и шумовых текстур.
Плотность по глубине 0.004–0.018 плюс плавная приземная составляющая
0.04 у земли, сходящая к нулю на высоте 14 м. Exposure -0.35.

Бетон и мокрая дорога имеют сдержанную процедурную фактуру: мировая
привязка, мягкие вариации тона и шероховатости, неглубокий bump.
Дальняя архитектура текстурирована слабее ближней стены. UV и геометрия
не изменялись; внешних текстурных файлов и displacement нет.

Eevee: 128 сэмплов изображения, 64 объёма, плитка 4 px, диапазон 600 м.
Объёмные тени и ray tracing выключены. Тени поверхностей с накоплением.
'''+s['render_budget']+'\n'
note=bpy.data.texts['Fashion | Author city atmosphere guide'];note.clear();note.write(text);note.use_module=False
surface_text=bpy.data.texts['Fashion | Restrained surfaces.py'];surface_text.clear();surface_text.write((ROOT/'Scripts/texture_city_surfaces.py').read_text(encoding='utf-8'));surface_text.use_module=False
bpy.data.materials['CITY3 | Close wall charcoal'].diffuse_color=(.11,.125,.145,1)
s['urban_blockout_status']='Author CITY3 preserved; darker near fog, walking Angels and restrained surface texture'
s.frame_set(1);hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
report='''# CITY3 — доработка атмосферы, Ангелы и фактура

Мастер: `blender/persona_01.blend`, сцена `Fashion | City`.
Точный ракурс независимой копии `HUB.01 | Room`, 20 мм, 1920×1080.
Все 120 объектов авторской CITY3 и исходная камера сохранены.

Ослаблены общее заполнение и равномерное освещение тумана. Добавлен
плавный туман у земли внутри того же объёма; дорога и нижние части
дальних силуэтов уходят в дымку. Два локальных луча происходят из
светящихся областей City Lighters; всего 7 источников.

Возвращены семь Ангелов с существующей записанной ходьбой. Меши, риги
и циклы сверены с исходниками; только маршруты перенесены в видимые
проходы. Геометрические пробы маршрутов не выявили препятствий,
подошвы сохраняют исходный зазор 6 мм над землёй.

Ближняя стена получила читаемую фактуру бетона; дорога — неоднородную
шероховатость и неглубокую неровность. Фактура процедурная, закреплена
в мировых координатах, без изменения геометрии, UV или внешних карт.

'''
report+=f"Замер после прогрева: **{bench['warm_average_s']:.2f} с/кадр**.\n"
report+=f"Видеотест: **{video['frames']} кадров, {video['clip_duration_s']:.1f} с**, 1920×1080, 30 fps; {video['wall_average_s']:.2f} с/кадр.\n"
report+=f"Оценка 600 кадров при этих настройках: **{video['estimated_600_frames_minutes']:.1f} мин**.\n"
report+='Время зависит от нагрузки GPU и дальнейших изменений сцены.\n\n'
report+='Проверки: verification.json, character_preservation.json, walking_routes.json, benchmark.json, stability.json. Резервные копии до этой доработки сохранены рядом.\n'
(OUT/'DELIVERY.md').write_text(report,encoding='utf-8')
print('REVISION_DELIVERY_SAVED '+json.dumps(decoded),flush=True)
