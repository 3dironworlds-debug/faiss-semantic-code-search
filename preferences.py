"""Persist only the interface language; no project paths or queries."""
import json
import os
from pathlib import Path
import sys
import tempfile

def preference_path():
    if os.name == 'nt':
        base = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Application Support'
    else:
        base = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    return base / 'IronCrow' / 'FAISS-Semantic-Code-Search' / 'preferences.json'

def read_language(path):
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8')).get('language')
        return value if value in ('en','fa') else 'en'
    except (OSError,ValueError,AttributeError,TypeError):
        return 'en'

def save_language(path,language):
    if language not in ('en','fa'): return False
    path = Path(path)
    temp = None
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='\n',dir=path.parent,delete=False) as f:
            temp=Path(f.name);json.dump({'language':language},f);f.write('\n')
        temp.replace(path)
        return True
    except OSError:
        return False
    finally:
        if temp is not None:
            try:temp.unlink(missing_ok=True)
            except OSError:pass
