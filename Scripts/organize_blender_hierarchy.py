"""Compatibility entry point for the canonical single-scene organizer."""
import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import HIERARCHY,require_master
_module=runpy.run_path(str(HIERARCHY))
def organize():
    require_master()
    return _module['organize']()
def check():
    require_master()
    return _module['check']()
if __name__=='__main__':
    require_master()
    runpy.run_path(str(HIERARCHY),run_name='__main__')
