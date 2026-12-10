"""Shared paths and helpers for the Winx Club - Moonlight Quest tools."""
import hashlib, io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
HE_DIR = os.environ.get('TIRGUMIM_HE_DIR') or os.path.join(ROOT, 'translation', 'he')
DEFAULT_GAME = os.environ.get('WINX_GAME') or r'D:\SteamLibrary\steamapps\common\Winx Club - Moonlight Quest'
DATA = 'WCMQ_Data'
LOC = os.path.join(DATA, 'StreamingAssets', 'Localization', 'loc.bytes')
METADATA = os.path.join(DATA, 'il2cpp_data', 'Metadata', 'global-metadata.dat')


def load_json(path):
    if not os.path.exists(path):
        return {}
    with io.open(path, encoding='utf-8') as f:
        return json.load(f)


def save_json(path, data, indent=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write('\n')


def H(s):
    """Key of an English text: the first 16 hex digits of SHA-256 over its UTF-8 bytes (exact text, no
    normalisation; the proxy hashes what TextMeshPro is given the same way, tools/proxy/src/sha.rs)."""
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:16]
