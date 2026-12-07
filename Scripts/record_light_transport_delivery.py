"""Record the verified lighting revision; no render-setting overrides."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionLightTransport'
sys.path.insert(0,str(ROOT/'Scripts'));import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City'
b=json.loads((OUT/'benchmark.json').read_text(encoding='utf-8'));v=json.loads((OUT/'video_timing.json').read_text(encoding='utf-8'));q=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
fixture=json.loads((OUT/'fixture_check.json').read_text(encoding='utf-8'));contribution=json.loads((OUT/'real_light_contribution.json').read_text(encoding='utf-8'))
clip=bpy.data.movieclips.load(str(OUT/'persona_city_final.mp4'));assert list(clip.size)==[1920,1080] and clip.frame_duration==60;bpy.data.movieclips.remove(clip)
text='''PERSONA — ОСВЕЩЕНИЕ АРХИТЕКТУРЫ И ВОЗДУХА, 2026-11-17
Переоткрыть persona_01.blend → Fashion | City → F12.
1920×1080, Eevee, камера HUB Room 20 мм, кадры 1–600 / 30 fps.
Общая иерархия остаётся в 00 | PERSONA; стандартное редактирование сохранено.

СВЕТ
Четыре исходных City Lighters сохранены. Площадные источники вынесены
перед огибающую их светящихся поверхностей, чтобы исключить самоперекрытие.
Мощность реального освещения увеличена: свет влияет на фасады, дорогу
и объём воздуха. Два направленных источника также участвуют в освещении
поверхностей; компенсируют непрямой свет Eevee из тех же световых областей.
Два новых светильника закреплены под существующими перекрытиями B Floor 02
и A Lower occupied link to B. Всего девять источников, включая слабый
диффузный возврат. Основные источники имеют тени; локальные компенсирующие
источники используют упрощение без теней для мягкого рассеянного заполнения.
Один плавный объём без шумовой плотности и без самосвечения.
Emission уменьшена с 6000 до 400; второй широкий bloom удалён.
Оставлен один слабый малый Fog Glow. Верхний светящийся колпачок источника
Cube.018 ограничен материалом по мировой высоте 174–175 м: нет белого
кружка над ближним мостом. Геометрия самого источника не изменена.

ПОВЕРХНОСТИ
Дальние фасады: минеральное зерно в нескольких физических масштабах,
поры, разница бетонных отливок и редкие стыки. Растянутые линии удалены.
Ближний бетон и мокрый зернистый асфальт сохранены. Добавлено мелкое
монохромное зерно изображения; его сила не зависит от объёмных сэмплов.
Зерно меняется между кадрами, не меняя среднюю экспозицию.

ПРОВЕРКИ
120 авторских объектов CITY3, исходная камера HUB, сторонние ресурсы
и записанная ходьба всех семи Ангелов сохранены. Новые светильники имеют
опору, наружные нормали, разнесённые видимые поверхности и свободный
проход под ними. Иерархия и обычный рендер проверены после открытия.
Отдельный диагностический рендер с выключенным реальным светом
подтвердил его вклад в фасады, туман и дорогу при неизменной emission.
'''
text+=f"Обычный рендер кадра 5: {q['native_render_parity']['exact_pixel_fraction']*100:.6f}% точного совпадения.\n"
text+=f"RTX 3090: {b['warm_seconds']:.2f} с/кадр PNG; видеотест {v['average_seconds']:.2f} с/кадр.\nОценка 600 кадров: {v['estimate_600_minutes']:.1f} мин при текущей нагрузке.\n"
text+='Видеотест: 60 кадров / 2 секунды. Полные 600 кадров не рендерились.\n'
note=bpy.data.texts['Fashion | Author city atmosphere guide'];note.clear();note.write(text);note.use_module=False
s['render_measured_warm_seconds']=b['warm_seconds'];s['render_measured_video_seconds']=v['average_seconds'];s['native_f12_parity']=q['native_render_parity']['exact_pixel_fraction']
s['render_budget']=f"RTX 3090: {b['warm_seconds']:.2f}s PNG / {v['average_seconds']:.2f}s video; ~{v['estimate_600_minutes']:.1f}min per 600 frames"
s['visual_surface_revision']='Metric mineral concrete and casting panels; no stretched stripe texture'
s['lighting_revision']='Source-coupled surface and atmospheric lighting; undercroft fixtures, restrained glare, fine film grain'
for ob in bpy.data.collections['CITY3 | Atmosphere and lighting'].all_objects:
    if ob.name.startswith('CITY3 | Street shaft from '):ob['purpose']='Source-aligned diffuse and atmospheric fill; primary areas provide architectural shadows'
t=bpy.data.texts['Fashion | Coupled city light.py'];t.clear();t.write((ROOT/'Scripts/revise_city_light_transport.py').read_text(encoding='utf-8'));t.use_module=False
s.frame_set(1);hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
(OUT/'DELIVERY.md').write_text(text,encoding='utf-8');print('LIGHT_TRANSPORT_DELIVERY_RECORDED',flush=True)
