"""Write current material direction and measured delivery facts; no visual overrides."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionSurfaceRevision'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City'
b=json.loads((OUT/'benchmark.json').read_text(encoding='utf-8'))
v=json.loads((OUT/'video_timing.json').read_text(encoding='utf-8'))
q=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
clip=bpy.data.movieclips.load(str(OUT/'persona_city_final.mp4'))
assert list(clip.size)==[1920,1080] and clip.frame_duration==60 and clip.fps==30
bpy.data.movieclips.remove(clip)
text='''PERSONA — CITY3: ЧИТАЕМАЯ ФАКТУРА И ЛОКАЛЬНЫЙ ОСЛЕПЛЯЮЩИЙ СВЕТ
Обновление по последнему уточнению автора, 2026-11-17.

Переоткрыть persona_01.blend → Fashion | City → обычный F12.
Все настройки сохранены; никакие подготовительные скрипты не нужны.
1920×1080, 30 fps, 1–600 кадров, Eevee. Камера — независимая точная
копия HUB.01 | Room, 20 мм. Авторские здания и семь ходящих Ангелов сохранены.
Общая иерархия проекта доступна в 00 | PERSONA. Preferences не изменены.

БЕТОН
Три пространственных масштаба: длинные вертикальные минеральные полосы,
неоднородность отливки и зернистая поверхность. Дальние фасады сохраняют
видимую фактуру в цвете; затухает контраст в тумане, а не сам материал.
Ближняя стена имеет мелкий рельеф и редкие мягкие швы отливки в шейдере.
Текстуры закреплены в мировых координатах. UV и геометрия не изменялись.

ДОРОГА
Зернистый тёмный асфальт, неравномерная влажность и разбитые отражения.
Водяной слой повторяет рельеф основания. Отдельной гладкой зеркальной
нормали нет. Экранные отражения Eevee — половинное разрешение.

СВЕТ
Прежние City Lighters: яркие белые ядра и два масштаба оптического
рассеяния, ограниченные яркими источниками. Общая экспозиция -0.35.
Объёмные тени включены: здания создают тёмные зоны между световыми
проходами. Приземный туман и постепенное исчезновение города сохранены.
128 сэмплов изображения, 64 объёма, плитка 4 px.

ПРОВЕРКИ
Повторное открытие, полная иерархия, стандартное редактирование,
сохранность 120 объектов архитектуры, камеры HUB, сторонних ресурсов
и записанной ходьбы семи Ангелов. Прямой рендер из сохранённой стартовой
сцены сравнён с проверочным кадром. Видеотест 60 кадров / 2 секунды.
'''
text+=f"RTX 3090: {b['warm_seconds']:.2f} с/кадр PNG, {v['average_seconds']:.2f} с/кадр видео.\n"
text+=f"Оценка 600 кадров при текущей нагрузке: {v['estimate_600_minutes']:.1f} мин.\n"
text+=f"Прямой рендер: {q['native_render_parity']['exact_pixel_fraction']*100:.6f}% пикселей совпадают точно.\n"
note=bpy.data.texts['Fashion | Author city atmosphere guide'];note.clear();note.write(text);note.use_module=False
s['render_measured_warm_seconds']=b['warm_seconds'];s['render_measured_video_seconds']=v['average_seconds']
s['render_budget']=f"RTX 3090: {b['warm_seconds']:.2f} s PNG, {v['average_seconds']:.2f} s video; estimated {v['estimate_600_minutes']:.1f} min / 600 frames"
s['native_f12_parity']=q['native_render_parity']['exact_pixel_fraction']
s.frame_set(1);hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
(OUT/'DELIVERY.md').write_text(text,encoding='utf-8')
print('SURFACE_DELIVERY_RECORDED',flush=True)
