"""TextMeshPro default texts (m_text) in the serialized files we patch (level0, resources.assets).

These files have no type trees, so MonoBehaviours are read raw: base fields (GameObject PPtr, enabled, script
PPtr, name), Graphic fields, then m_text (offset found as in the Esports Manager 2026 tools). A TMP component on a
GameObject that also has BalioStudio.LocalizedTMP / LocalizationTMP gets its text from loc.bytes, so only the
others are listed. Most of the remaining level texts are developer placeholders (French, "New Text") that the
code overwrites; the prefabs in resources.assets hold the mini-game HUD defaults.

    python tools/scenes.py      -> work/en/scenes.json {H(English): {"en", "where": [...]}}
"""
import os, re, struct
from common import DATA, DEFAULT_GAME, WORK, H, save_json

FILES = ['level0', 'resources.assets']
TMP = ('TMPro.TextMeshProUGUI', 'TMPro.TextMeshPro')
LOC = ('BalioStudio.LocalizationTMP', 'BalioStudio.LocalizedTMP')
_S = {}


def scripts(game):
    if not _S:
        import UnityPy
        env = UnityPy.load(os.path.join(game, DATA, 'globalgamemanagers.assets'))
        for o in env.objects:
            if o.type.name == 'MonoScript':
                s = o.read()
                _S[('globalgamemanagers.assets', o.path_id)] = (s.m_Namespace + '.' if s.m_Namespace else '') + s.m_ClassName
    return _S


def script_of(o, raw):
    fid, pid = struct.unpack_from('<iq', raw, 16)
    sf = o.assets_file
    try:
        fn = sf.name if fid == 0 else os.path.basename(sf.externals[fid - 1].path)
    except IndexError:
        return '?'
    return _S.get((fn.lower(), pid), '?')


def read_str(raw, off):
    n = struct.unpack_from('<i', raw, off)[0]
    if not 0 <= n <= len(raw) - off - 4:
        return None
    try:
        return raw[off + 4:off + 4 + n].decode('utf-8')
    except UnicodeDecodeError:
        return None


def tmp_text_offset(raw):
    n = struct.unpack_from('<i', raw, 28)[0]
    if not 0 <= n < len(raw):
        return None
    off = 32 + n + (-n) % 4
    if off + 60 > len(raw) or struct.unpack_from('<i', raw, off + 52)[0] != 0:
        return None
    return off + 56 if read_str(raw, off + 56) is not None else None


def set_str(raw, off, text):
    n = struct.unpack_from('<i', raw, off)[0]
    end = off + 4 + n + (-n) % 4
    b = text.encode('utf-8')
    return raw[:off] + struct.pack('<i', len(b)) + b + b'\0' * ((-len(b)) % 4) + raw[end:]


def scan(env):
    """Yield (object, raw, m_text offset, text, GameObject name) for unlocalized TMP texts."""
    gos, loc, tmps = {}, set(), []
    for o in env.objects:
        if o.type.name == 'GameObject':
            try:
                gos[o.path_id] = o.read().m_Name
            except Exception:
                pass
        elif o.type.name == 'MonoBehaviour':
            raw = o.get_raw_data()
            if len(raw) < 32:
                continue
            sc = script_of(o, raw)
            go = struct.unpack_from('<q', raw, 4)[0]
            if sc in LOC:
                loc.add(go)
            elif sc in TMP:
                tmps.append((o, raw, go))
    for o, raw, go in tmps:
        if go in loc:
            continue
        off = tmp_text_offset(raw)
        t = read_str(raw, off) if off else None
        if t and re.search('[A-Za-z]{2}', t):
            yield o, raw, off, t, gos.get(go, '')


def main(game=DEFAULT_GAME):
    import UnityPy
    scripts(game)
    out = {}
    for f in FILES:
        for o, raw, off, t, go in scan(UnityPy.load(os.path.join(game, DATA, f))):
            out.setdefault(H(t), {'en': t, 'where': []})['where'].append(f'{f}:{o.path_id}:{go}')
    save_json(os.path.join(WORK, 'en', 'scenes.json'), out)
    print(len(out), 'scene texts')


if __name__ == '__main__':
    main()
