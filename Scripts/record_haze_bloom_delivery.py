"""Record the measured current CITY3 revision; do not change artistic settings."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionHazeBloom'
sys.path.insert(0,str(ROOT/'Scripts'));import organize_blender_hierarchy as hierarchy
from fashion_atmosphere_state import geometry_snapshot
s=bpy.context.scene;assert s.name=='Fashion | City'
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
b=read('benchmark.json');v=read('video_timing.json');q=read('verification.json');h=read('haze_check.json');stability=read('encoded_video_stability.json')
max_drift=max(p[region]['mean_brightness_drift_8bit'] for p in stability for region in ['close_wall','distant_facades','asphalt'])
assert max_drift<.25,('Unexpected lighting drift',max_drift)
baseline=read('baseline.json');s.frame_set(1);bpy.context.view_layer.update()
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==baseline['city_geometry'],'Master changed after validation'
assert all(list(bpy.data.objects[name].location)==value for name,value in baseline['all_light_positions'].items())
clip=bpy.data.movieclips.load(str(OUT/'persona_city_final.mp4'))
assert list(clip.size)==[1920,1080] and clip.frame_duration==60;bpy.data.movieclips.remove(clip)
note='''PERSONA — МЯГКИЙ ПЕРЕСВЕТ И БЛИЖНИЙ ТУМАН, 2026-11-17
Переоткрыть persona_01.blend → Fashion | City → обычный F12.
1920×1080, Eevee, независимая камера HUB Room 20 мм, 1–600 / 30 fps.
Общее дерево доступно в 00 | PERSONA; стандартное редактирование сохранено.

ОСНОВА
Учтена новая авторская версия мастер-файла от 12:30 2026-11-17:
121 объект архитектуры CITY3, пять City Lighters, включая новый Cube.022,
13 реальных источников. Все авторские меши, UV, трансформации и положения
света сохранены. Исходная HUB-камера, семь Ангелов, риги и записанная
ходьба сохранены. Расстановка города и маршруты не перестраивались.

ПЕРЕСВЕТ И ПРОЁМЫ
Прямоугольная emission заменена у четырёх проёмов независимым плавным
спадом к границам их светящихся участков. Маски в локальных координатах
источника следуют за ним при обычном перемещении. У Cube.022 удалена
унаследованная от Cube.018 жёсткая отсечка на чужой мировой высоте.
Оригинальная верхняя маска Cube.018 сохранена для правого проёма.
Мягкий Bloom усиливает пересвет ярких ядер, сохраняя тёмную близкую стену.
Основные AREA продолжают освещать архитектуру и давать тени; существующие
направленные заполнения направлены от источников к ближней улице.
Заполнение без теней компенсирует рассеянный непрямой свет Eevee.

ВОЗДУХ И ПОВЕРХНОСТИ
Один общий объём: плавный туман дальнего города, низкий слой у дороги
и дополнительный плавно затухающий ближний воздух на первых 26 метрах.
Он снижает контраст ближайшего Ангела на дистанции примерно 12 метров;
материал персонажа не осветлялся. Плотность без шума и самосвечения.
Минеральный бетон, мокрый зернистый асфальт и мелкое монохромное зерно
кадра сохранены. Общая экспозиция не повышалась.

ПРОВЕРКА
Повторное открытие мастера, полная иерархия, независимые материалы,
неизменность авторской постановки, камер и ходьбы проверены через API.
'''
note+=f"Обычный рендер кадра 5: {q['native_render_parity']['exact_pixel_fraction']*100:.6f}% точного совпадения с проверочным PNG.\n"
note+=f"Eevee / RTX 3090: {b['warm_seconds']:.2f} с/кадр PNG после прогрева.\n"
note+=f"Видеотест: {v['frames']} кадров / 2 секунды, {v['average_seconds']:.2f} с/кадр; оценка 600 кадров — {v['estimate_600_minutes']:.1f} мин при текущей нагрузке.\n"
note+='Проверены соседние кадры и средняя яркость неподвижных областей; зерно намеренно меняется между кадрами. Полные 600 кадров не рендерились.\n'
note+=f"Максимальный сдвиг средней яркости в проверенных статичных областях: {max_drift:.3f} из 255.\n"
t=bpy.data.texts.get('Fashion | Author city atmosphere guide') or bpy.data.texts.new('Fashion | Author city atmosphere guide');t.clear();t.write(note);t.use_module=False
s['render_measured_warm_seconds']=b['warm_seconds'];s['render_measured_video_seconds']=v['average_seconds'];s['native_f12_parity']=q['native_render_parity']['exact_pixel_fraction']
s['render_budget']=f"RTX 3090: {b['warm_seconds']:.2f}s PNG / {v['average_seconds']:.2f}s video; ~{v['estimate_600_minutes']:.1f}min per 600 frames"
s['lighting_revision']='Current author sources preserved; independent soft aperture radiance, forward scattering and visible soft bloom'
s['atmosphere_revision']='One continuous volume with smooth near-street extinction affecting the existing walking Angels'
s.frame_set(1);hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
(OUT/'DELIVERY.md').write_text(note,encoding='utf-8')
print('HAZE_BLOOM_DELIVERY_RECORDED',flush=True)
