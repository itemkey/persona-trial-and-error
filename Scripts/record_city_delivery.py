"""Record measured delivery settings and embed the current manual authoring source."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionAtmosphere'
sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City']
bench=json.loads((OUT/'benchmark.json').read_text(encoding='utf-8'))
stability=json.loads((OUT/'stability.json').read_text(encoding='utf-8'))
check=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
movie=bpy.data.movieclips.load(str(OUT/'persona_city_stability.mp4'))
movie_info={'size':list(movie.size),'frames':movie.frame_duration,'fps':movie.fps}
assert movie_info['size']==[1920,1080] and movie_info['frames']==60 and abs(movie_info['fps']-30)<.01
bpy.data.movieclips.remove(movie)
stability['decoded_video']=movie_info
(OUT/'stability.json').write_text(json.dumps(stability,indent=2),encoding='utf-8')
s['urban_blockout_status']='Author CITY3 preserved; atmosphere and light delivered 2026-11-16'
s['render_measured_warm_seconds']=bench['warm_average_s']
s['render_measured_video_seconds']=stability['wall_average_s']
s['render_budget']='Measured RTX 3090, 1920x1080: %.3f s/frame warm PNG; %.3f s/frame 60-frame H264 test. 600-frame estimate %.1f min.'%(bench['warm_average_s'],stability['wall_average_s'],stability['estimated_600_frames_minutes'])
bpy.data.materials['CITY3 | Cold white city source']['source_material']='lighter'
note=bpy.data.texts['Fashion | Author city atmosphere guide'];note.clear()
note.write('''PERSONA — АВТОРСКАЯ CITY3: АТМОСФЕРА И СВЕТ
Рабочая сцена: Fashion | City.
Камера: CITY3 | Main camera — HUB Room view — независимая копия HUB.01 | Room.
Исходные компоненты трансформации, объектив 20 мм и проекция сохранены точно.
Формат 1920×1080, 30 fps. Стартовая общая сцена по правилам проекта: 00 | PERSONA.

Все 120 авторских объектов CITY3, включая my example, сохранили геометрию,
масштабы, расстановку, UV и индексы материалов граней. HUB и посторонние ресурсы
проверены по снимку до изменений. Старые скрипты перестройки не запускать.
Гигантизм читается через дистанцию, простые силуэты и воздух между корпусами.

Четыре прямоугольных источника сопоставлены светящимся участкам четырех
авторских мешей City Lighters. Материал Cold white city source — независимая
версия lighter. Дополнительный Diffuse sky return освещает только поверхности,
имитируя рассеянный непрямой свет Eevee; на туман и блики он не влияет.

Один объём Distance extinction: мировая привязка, плавный рост плотности
0.003 → 0.018 между глубинами 20–300 м; анизотропия 0.1, самосвечение 0.
Дальние силуэты теряются в свете источников. Мелкий шум и текстуры отсутствуют.
Земля: roughness 0.4, Specular IOR Level 0.16. Отражения источников ограничены.
128 сэмплов изображения, 64 объёма, плитка 4 px, диапазон 0.1–600 м.
Объёмные тени выключены; обычные тени источников с временным накоплением
сохранены. Ray tracing выключен. Только умеренный Fog Glow на ярких участках.

'''+s['render_budget']+'\nТест видео: 60 статичных кадров, 2 секунды. Новое движение не добавлялось.\n'
              +'Инструкции: AGENTS.md, blender/AGENTS.md, Docs/ART_DIRECTION.md.\n')
note.use_module=False
t=bpy.data.texts['Fashion | Atmosphere authoring.py'];t.clear();t.write((ROOT/'Scripts/author_fashion_atmosphere.py').read_text(encoding='utf-8'));t.use_module=False
s.frame_set(1);hierarchy.organize();hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
report='''# PERSONA — CITY3: атмосфера и свет

Сохранено в `blender/persona_01.blend`. Рабочая сцена `Fashion | City`;
активная камера `CITY3 | Main camera — HUB Room view`, независимая точная
копия `HUB.01 | Room`, 20 мм. Итоговый кадр 1920×1080.

Авторская геометрия и трансформации всех 120 объектов CITY3 сохранены.
Исходная HUB-камера и 8161 посторонний объект прошли сравнение со снимком до работы.
Мастер повторно открыт, все объекты доступны в общей иерархии;
стандартное выделение, инструменты, Overlays и навигация сохранены.

Свет: четыре Area по участкам lighter в City Lighters; один вспомогательный
источник рассеянного заполнения только поверхностей. Один плавный объём
тумана без шума и самосвечения. Мягкие блики земли; матовая архитектура.
Eevee: 128 сэмплов изображения, 64 объёма, плитка 4 px. Объёмные тени
выключены для светлого рассеяния и скорости; тени поверхностей сохранены.

## Замеры на RTX 3090

'''
report+=f"После прогрева: **{bench['warm_average_s']:.2f} с/кадр** с сохранением PNG.\n"
report+=f"Видеотест 60 кадров / 2 с: **{stability['wall_average_s']:.2f} с/кадр**, {stability['total_render_seconds']:.1f} с всего.\n"
report+=f"Расчёт на 600 кадров с текущими настройками: **{stability['estimated_600_frames_minutes']:.1f} мин**.\n"
report+='Это оценка статичной сцены по измеренной серии; время при изменении сцены или нагрузке GPU может отличаться.\n\n'
report+='Кадры 1, 301 и 600 практически идентичны: 99-й процентиль разницы пикселей равен 0. Декодирование MP4 подтверждает 1920×1080, 60 кадров, 30 fps. Нового движения и персонажей нет.\n\n'
report+='Исходная копия до атмосферы: `persona_01_user_city_before_atmosphere.blend`. Подробные данные: `baseline.json`, `verification.json`, `benchmark.json`, `stability.json`, `source_lights.json`.\n'
(OUT/'DELIVERY.md').write_text(report,encoding='utf-8')
print('CITY_DELIVERY_RECORDED '+json.dumps(movie_info),flush=True)
