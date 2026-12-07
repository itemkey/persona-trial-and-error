
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/AngelCalmWalk';sys.path.insert(0,str(ROOT/'Scripts'))
import organize_blender_hierarchy as hierarchy
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s
q=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
clip=bpy.data.movieclips.load(str(OUT/'calm_walk_city.mp4'));assert clip.frame_duration==72 and list(clip.size)==[960,540];bpy.data.movieclips.remove(clip)
notes='''СПОКОЙНАЯ ХОДЬБА ANGEL — 2026-11-17
Семь независимых городских Ангелов используют Calm relaxed walk в NLA.
Плечи опущены, кисти продолжают предплечья, руки свободнее висят у бёдер.
Корпус спокойнее; опорная нога почти прямая, переносная мягко сгибается.
Скорость маршрутов уменьшена на 28%, шаг согласован с новой скоростью.
Начальные места и направления маршрутов сохранены, темп и фазы различаются.
Исходные клипы сохранены в отключённых ARCHIVE-дорожках, исходные действия
маршрутов сохранены с Fake User. Библиотечные персонажи не изменены.
Контакт стоп запечён обычными ключами: проверен зазор подошв около 6 мм.
Переход цикла замкнут; новые материалы, геометрия или риги не создавались.
Камера, архитектура, свет, туман и настройки полного рендера сохранены.
Проверочное видео: 72 кадра, 30 fps, 960×540; мастер остаётся 1920×1080.
Переоткрыть persona_01.blend → Fashion | City. Анимация работает без скриптов.
'''
for title,file in [('Fashion | Calm walk.py','relax_angel_walk.py'),('Fashion | Calm hand controls.py','settle_calm_walk_controls.py')]:
    t=bpy.data.texts.get(title) or bpy.data.texts.new(title);t.clear();t.write((ROOT/'Scripts'/file).read_text(encoding='utf-8'));t.use_module=False
t=bpy.data.texts.get('Fashion | Calm walk guide') or bpy.data.texts.new('Fashion | Calm walk guide');t.clear();t.write(notes);t.use_module=False
guide=bpy.data.texts.get('Fashion | Author city atmosphere guide')
if guide:
    text=guide.as_string().replace('света сохранены. Исходная HUB-камера, семь Ангелов, риги и записанная\nходьба сохранены. Расстановка города и маршруты не перестраивались.','света сохранены. Исходная HUB-камера, геометрия семи Ангелов и риги\nсохранены. Ходьба обновлена по следующему запросу: см. Fashion | Calm walk guide.')
    guide.clear();guide.write(text)
s.frame_set(1);s.render.filepath='//../Artifacts/AngelCalmWalk/calm_walk_city.png'
assert s.render.resolution_percentage==100 and (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
hierarchy.organize();hierarchy.check();bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
(OUT/'DELIVERY.md').write_text(notes,encoding='utf-8');print('CALM_WALK_DELIVERY_SAVED',flush=True)
