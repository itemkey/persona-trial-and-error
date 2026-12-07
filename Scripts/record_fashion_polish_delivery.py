"""Record measured settings and native render parity in the already verified master."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPolish'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City'
bench=json.loads((OUT/'benchmark.json').read_text(encoding='utf-8'))
video=json.loads((OUT/'video_timing.json').read_text(encoding='utf-8'))
check=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
clip=bpy.data.movieclips.load(str(OUT/'persona_city_final.mp4'))
decoded={'resolution':list(clip.size),'frames':clip.frame_duration,'fps':clip.fps}
assert decoded=={'resolution':[1920,1080],'frames':60,'fps':30.0}
bpy.data.movieclips.remove(clip)
video['decoded_file']=decoded;(OUT/'video_timing.json').write_text(json.dumps(video,indent=2),encoding='utf-8')
text='''PERSONA — ГОТОВЫЙ ГОРОД: ОТКРЫТЬ ФАЙЛ → F12
По выбору автора от 2026-11-17 мастер открывается в Fashion | City.
Обычный F12 использует все сохранённые настройки города; отдельный
настроечный скрипт не требуется. Если Blender уже был открыт во время
фонового обновления, заново откройте persona_01.blend.
Полная иерархия проекта остаётся в 00 | PERSONA; HUB и его настройки
самостоятельны. Общие горячие клавиши и Preferences не изменялись.

КАМЕРА И АРХИТЕКТУРА
CITY3 | Main camera — HUB Room view: точная независимая копия HUB.01 | Room.
20 мм, 1920×1080, 30 fps, 1–600 кадров. Камера неподвижна.
Все 120 авторских объектов CITY3 сохранили геометрию, UV и трансформации.
Семь независимых Ангелов ходят по ранее проверенным маршрутам; исходные
меши, риги и записанные циклы не изменены.

МАТЕРИАЛЫ И СВЕТ
Бетон: слабая вертикальная неоднородность и мелкая пористость; bump
4.5 мм на ближней стене, 6 мм на архитектуре, с ослаблением по дистанции.
Мокрый асфальт: шероховатая основа, неоднородный тонкий водяной слой
с отдельной мягкой нормалью. Coat roughness 0.06–0.16, IOR 1.333.
Отражения Eevee в половинном разрешении, с шумоподавлением.
Светящиеся участки City Lighters ярче; Fog Glow усиливает только яркие
ядра. Exposure остаётся -0.35, общая атмосфера и приземный туман сохранены.
Семь источников, один объём без самосвечения и шумовых текстур.

ПРОВЕРКА И СКОРОСТЬ
Прямой рендер кадра 5 из стартовой сцены, без переключения сцены и
подготовительных скриптов, сравнён с фоновым рендером того же кадра.
'''
parity=check['native_render_parity']
text+=f"Точное совпадение: {parity['exact_pixel_fraction']*100:.6f}% пикселей; максимальная разница {parity['max_rgb']:.8f}.\n"
text+=f"RTX 3090: после прогрева {bench['warm_seconds']:.2f} с/кадр PNG; видеотест {video['average_seconds']:.2f} с/кадр.\n"
text+=f"Оценка 600 кадров: {video['estimate_600_minutes']:.1f} мин при текущей сцене и нагрузке.\n"
text+='Eevee 128 сэмплов изображения, 64 объёма, плитка 4 px, диапазон 600 м.\nВидеотест: 60 кадров / 2 секунды, 1920×1080, 30 fps.\n'
note=bpy.data.texts['Fashion | Author city atmosphere guide'];note.clear();note.write(text);note.use_module=False
s['render_measured_warm_seconds']=bench['warm_seconds'];s['render_measured_video_seconds']=video['average_seconds']
s['render_budget']=f"RTX 3090: {bench['warm_seconds']:.2f} s/frame PNG; {video['average_seconds']:.2f} s/frame video; {video['estimate_600_minutes']:.1f} min per 600 frames estimate"
s['native_f12_parity']=f"Frame 5: {parity['exact_pixel_fraction']*100:.6f}% exact pixels; max one 8-bit level"
s.frame_set(1);hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
report='''# PERSONA — одинаковый рендер и визуальная доработка

Мастер `blender/persona_01.blend` теперь открывается в `Fashion | City`.
После повторного открытия обычный F12 использует Eevee, 1920×1080,
согласованную камеру 20 мм, городской мир и композитинг. Полное дерево
доступно в `00 | PERSONA`; исходная сцена HUB самостоятельна.

Раньше рендер общей сцены использовал Cycles, 1600×960, мир HUB,
экспозицию -0.85 и не использовал городской композитинг. Это объясняет
расхождение с присланным пользователю изображением.

Бетон получил более мелкий рельеф, слабые вертикальные изменения тона
и фильтрацию деталей по дистанции. Асфальт состоит из шероховатой
основы и тонкого неоднородного влажного слоя; отражает реальные
светящиеся проёмы через экранные отражения Eevee. Белые ядра источников
и мягкие ореолы усилены без изменения общей экспозиции и плотности тумана.

'''
report+=f"Рендер кадра 5 напрямую из сохранённой стартовой сцены совпал с фоновым на **{parity['exact_pixel_fraction']*100:.6f}% пикселей**; оставшаяся разница не больше 1/255.\n\n"
report+='Все 120 архитектурных объектов, исходная камера HUB, 8161 посторонний объект и записанная ходьба всех семи Ангелов сохранены. Общая иерархия и стандартное редактирование проверены после повторного открытия.\n\n'
report+=f"RTX 3090: **{bench['warm_seconds']:.2f} с/кадр** после прогрева. Видеотест: **{video['average_seconds']:.2f} с/кадр**, 60 кадров / 2 с. Оценка 600 кадров: **{video['estimate_600_minutes']:.1f} мин**. Время зависит от нагрузки GPU и будущих изменений сцены.\n\n"
report+='Файлы: persona_city_final.png, persona_city_final.mp4; проверки: verification.json, benchmark.json, video_timing.json. Резервная копия до изменений: persona_01_before_polish.blend.\n'
(OUT/'DELIVERY.md').write_text(report,encoding='utf-8')
print('FINAL_DELIVERY_RECORDED '+json.dumps(decoded),flush=True)
