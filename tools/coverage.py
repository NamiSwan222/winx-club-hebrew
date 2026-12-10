"""Coverage: every player-visible text has Hebrew. python tools/coverage.py [--list N]   (exit 1 until 100%)

- loc: every loc.bytes text (tables A, B, C; work/en/loc.json) that is not empty has Hebrew in
  translation/he/loc.json, with a Hebrew letter unless the English has no Latin word (numbers, tokens).
- literals: every candidate code literal (work/en/literals.json) is decided: Hebrew, null (not shown / not
  English) in translation/he/literals.json, or the same text as a loc text (it then gets the loc Hebrew).
- scenes: every TextMeshPro default text without a localization component in the patched files
  (work/en/scenes.json) is decided in translation/he/scenes.json (Hebrew or null = developer placeholder).
"""
import argparse, os, re, sys
from common import HE_DIR, WORK, load_json

HEB = re.compile('[א-ת]')
SAME = {'KEY_MG_DESCREF'}  # a row of W's the game measures box widths with: kept as it is


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', type=int, default=10)
    a = ap.parse_args()
    en = load_json(os.path.join(WORK, 'en', 'loc.json'))
    he = load_json(os.path.join(HE_DIR, 'loc.json'))
    miss = []
    total = 0
    for k, (nm, e) in en.items():
        if not e.strip():
            continue
        total += 1
        h = he.get(k)
        if nm in SAME and h == e:
            continue
        if not h or (re.search(r'(?<!#)\b[A-Za-z]{2,}', re.sub(r'#\w+|<[^>]*>', '', e)) and not HEB.search(h)):
            miss.append(('loc', k, nm, e))
    lit = load_json(os.path.join(WORK, 'en', 'literals.json'))
    he_lit = load_json(os.path.join(HE_DIR, 'literals.json'))
    loc_en = {e for _, e in en.values()}
    for h, v in lit.items():
        if h not in he_lit and v['en'] not in loc_en:
            miss.append(('literal', h, v['ctx'][0], v['en']))
    sc = load_json(os.path.join(WORK, 'en', 'scenes.json'))
    he_sc = load_json(os.path.join(HE_DIR, 'scenes.json'))
    for h, v in sc.items():
        if h not in he_sc:
            miss.append(('scene', h, v['where'][0], v['en']))
    n_all = total + len(lit) + len(sc)
    done = n_all - len(miss)
    by = {}
    for m in miss:
        by[m[0]] = by.get(m[0], 0) + 1
    print(f'loc {total - by.get("loc", 0)}/{total}, literals {len(lit) - by.get("literal", 0)}/{len(lit)}, '
          f'scenes {len(sc) - by.get("scene", 0)}/{len(sc)}: {100 * done / n_all:.2f}%')
    for m in miss[:a.list]:
        print('  missing', m[0], m[1], m[2], repr(m[3])[:80])
    sys.exit(1 if miss else 0)


if __name__ == '__main__':
    main()
