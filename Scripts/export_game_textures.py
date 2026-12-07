"""Export the master's packed game PNGs. Pass an output directory after -- to override SourceArt/Textures."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

import bpy


root = Path(__file__).resolve().parents[1]
if Path(bpy.data.filepath).resolve() != (root / str(PERSONA_MASTER)).resolve():
    raise RuntimeError('Open '+str(PERSONA_MASTER)+' before exporting game textures.')

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if len(args) > 1:
    raise ValueError('Expected a single output directory after --.')
out = Path(args[0]).resolve() if args else root / 'SourceArt/Textures'

exports = {}
for image in bpy.data.images:
    package = image.get('unreal_package')
    if package is None:
        continue
    if not re.fullmatch(r'/Game/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+', package):
        raise ValueError(f'Invalid Unreal package on {image.name}: {package}')
    if image.is_dirty or not image.packed_file or image.file_format != 'PNG':
        raise RuntimeError(f'Pack and save the edited PNG before export: {image.name}')
    path = out / (package.removeprefix('/Game/') + '.png')
    if path in exports:
        raise ValueError(f'Two images target {package}.')
    exports[path] = image

if not exports:
    raise RuntimeError('No packed game textures found.')
for path, image in exports.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(pending.name)
    try:
        with pending:
            pending.write(image.packed_file.data)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
print(f'Exported {len(exports)} game textures to {out}')
