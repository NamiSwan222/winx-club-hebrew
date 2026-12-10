r"""Build the Hebrew files into work/build and the pack's own files into work/pack/files.

    python tools/build.py [--game "<install>"] [--allow-missing]

- loc.bytes: the English block (language 1) with every text replaced by translation/he/loc.json (tables A, B, C);
  the other 25 languages and the key-name list stay as they are.
- global-metadata.dat: code literals rewritten to Hebrew when only the game's own code (Assembly-CSharp) uses
  them and they are sentences or format strings (a space or {N}): the hard-coded English copies of loc texts
  (arena, photo mode, Wind Rider race, mini-game HUD...) and translation/he/literals.json.
- labels.txt (pack): every translated English text -> Hebrew, keyed by H(English) and ^H(upper-case English),
  for the proxy to swap at display time (single words the code may also use as keys, texts built elsewhere).
- resources.assets, sharedassets0.assets, level0: Hebrew letters added to the dynamic TextMeshPro font sources
  (Philosopher, NotoSans-Regular, NotoSansThai-Regular = the global TMP fallback; tools/fonts.py) and the
  TextMeshPro default texts of translation/he/scenes.json.
make-pack turns the work/build files into bsdiff patches with output into tirgumim\\he\; the proxy (version.dll)
redirects the game to them only when started with -tirgumim_he (pack/redirect.cfg).
"""
import argparse, os, re, shutil, sys
import UnityPy
from common import DATA, DEFAULT_GAME, HE_DIR, LOC, METADATA, ROOT, WORK, H, load_json
import fonts, locfile, metadata, scenes

HEB_FONT = os.path.join(ROOT, 'fonts', 'src', 'varelaround__VarelaRound-Regular.ttf')
FONT_TARGETS = {'Philosopher', 'NotoSans-Regular', 'NotoSansThai-Regular'}
ASSET_FILES = ['resources.assets', 'sharedassets0.assets', 'level0']
OUT = os.path.join(WORK, 'build')
PACK = os.path.join(WORK, 'pack', 'files')


def esc(t):
    return t.replace('\\', '\\\\').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')


def translations(allow_missing=False):
    """(loc {key: he}, pairs {English: Hebrew} of every translated text)"""
    en = load_json(os.path.join(WORK, 'en', 'loc.json'))
    he = load_json(os.path.join(HE_DIR, 'loc.json'))
    missing = [k for k, (_, e) in en.items() if e.strip() and k not in he]
    if missing and not allow_missing:
        sys.exit(f'{len(missing)} loc texts without Hebrew (python tools/coverage.py)')
    pairs = {}
    for k, (_, e) in en.items():
        if k in he and e.strip():
            pairs.setdefault(e, he[k])
    lit = load_json(os.path.join(WORK, 'en', 'literals.json'))
    he_lit = load_json(os.path.join(HE_DIR, 'literals.json'))
    for h, v in lit.items():
        if he_lit.get(h):
            pairs.setdefault(v['en'], he_lit[h])
    sc = load_json(os.path.join(WORK, 'en', 'scenes.json'))
    he_sc = load_json(os.path.join(HE_DIR, 'scenes.json'))
    for h, v in sc.items():
        if he_sc.get(h):
            pairs.setdefault(v['en'], he_sc[h])
    return he, pairs


def build_loc(game, he):
    head, langs, tail = locfile.read(os.path.join(game, LOC))
    out = []
    for lid, b in langs:
        if lid == locfile.ENGLISH:
            h, tabs = locfile.parse_block(b)
            tabs = {t: [(i, he.get(f'{t}{i:08x}', s)) for i, s in rows] for t, rows in tabs.items()}
            b = locfile.build_block(h, tabs)
        out.append((lid, b))
    open(os.path.join(OUT, 'loc.bytes'), 'wb').write(locfile.write(head, out, tail))


def build_metadata(game, pairs):
    md = open(os.path.join(game, METADATA), 'rb').read()
    lits = metadata.literals(md)
    refs = load_json(os.path.join(WORK, 'inventory', 'literal_refs.json'))
    rep = {}
    for i, (l, r) in enumerate(zip(lits, refs)):
        he = pairs.get(l)
        if not he or not r or not all(x.lstrip('~').startswith('Assembly-CSharp') for x in r):
            continue
        if ' ' in l.strip() or re.search(r'\{\d', l):
            rep[i] = he
    open(os.path.join(OUT, 'global-metadata.dat'), 'wb').write(metadata.rewrite(md, rep))
    return len(rep)


def build_assets(game):
    sc = load_json(os.path.join(WORK, 'en', 'scenes.json'))
    he_sc = load_json(os.path.join(HE_DIR, 'scenes.json'))
    scenes.scripts(game)
    n_font = n_text = 0
    for f in ASSET_FILES:
        env = UnityPy.load(os.path.join(game, DATA, f))
        for o in env.objects:
            if o.type.name == 'Font':
                t = o.read_typetree()
                if t['m_Name'] in FONT_TARGETS:
                    t['m_FontData'] = list(fonts.add_hebrew(bytes(t['m_FontData']), HEB_FONT)[0])
                    o.save_typetree(t)
                    n_font += 1
        for o, raw, off, t, go in list(scenes.scan(env)):
            he = he_sc.get(H(t))
            if he:
                o.set_raw_data(scenes.set_str(raw, off, he))
                n_text += 1
        open(os.path.join(OUT, f), 'wb').write(env.file.save())
    return n_font, n_text


def write_pack(pairs):
    os.makedirs(os.path.join(PACK, 'tirgumim', 'he'), exist_ok=True)
    lines, seen = [], set()
    for en, he in sorted(pairs.items()):
        if not re.search('[A-Za-z]', en):
            continue
        for key in (H(en), '^' + H(en.upper())):
            if key not in seen:
                seen.add(key)
                lines.append(f'{key}\t{esc(he)}')
    open(os.path.join(PACK, 'tirgumim', 'he', 'labels.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    open(os.path.join(PACK, 'tirgumim', 'he', 'keep.txt'), 'w', encoding='utf-8', newline='\n').write('')
    shutil.copy(os.path.join(ROOT, 'pack', 'redirect.cfg'), os.path.join(PACK, 'tirgumim', 'he', 'redirect.cfg'))
    dll = os.path.join(WORK, 'proxy-target', 'release', 'tirgumim_proxy.dll')
    shutil.copy(dll, os.path.join(PACK, 'version.dll'))
    return len(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=DEFAULT_GAME)
    ap.add_argument('--allow-missing', action='store_true')
    ap.add_argument('--skip-assets', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    he, pairs = translations(a.allow_missing)
    build_loc(a.game, he)
    n_md = build_metadata(a.game, pairs)
    fa = (0, 0) if a.skip_assets else build_assets(a.game)
    n_lab = write_pack(pairs)
    print(f'loc: {len(he)} Hebrew texts; metadata: {n_md} literals; fonts: {fa[0]}; scene texts: {fa[1]}; labels: {n_lab}')


if __name__ == '__main__':
    main()
