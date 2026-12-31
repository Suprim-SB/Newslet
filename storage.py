#it loads and saves the article cache and api keys
import json 
from pathlib import Path 

HERE = Path(__file__).parent 
CACHEFILE = HERE / "news_cache.json"
KEYFILE = HERE / "keys.json"

def load_json(path, default):
    try:
        File = Path(path).read_text(encoding="utf-8")
        return json.loads(File)
    except (OSError, ValueError):
        return default
    
def save_json(path, data):
    try:
        File = json.dumps(data)
        Path(path).write_text(File, encoding="utf-8")
        return True
    except OSError:
        return False 

def load_keys(path=KEYFILE):
    return load_json(path, {})

def save_keys(keys, path=KEYFILE):
    return save_json(path, keys)

def load_cache(path=CACHEFILE):
    return load_json(path, {})

def save_cache(cache, path=CACHEFILE):
    return save_json(path, cache)