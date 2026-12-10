"""Write translator batches for untranslated text: python tools/todo.py [--size N]

work/todo/loc-NNN.json  [{"k": loc key, "ctx": key name, "en": English}]  one row per distinct English text
                        (sorted by key name, so dialogue lines stay in order)
work/todo/lit-NNN.json  [{"k": H(English), "ctx": [Class::Method], "en": English}]  code literals that are not
                        also a loc text
Translators write work/done/<same name>.json: {k: Hebrew | null} (null = not shown to players / not English);
tools/merge.py merges them into translation/he/.
"""
import argparse, os, shutil
from common import HE_DIR, WORK, load_json, save_json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--size', type=int, default=250)
    a = ap.parse_args()
    loc = load_json(os.path.join(WORK, 'en', 'loc.json'))
    lit = load_json(os.path.join(WORK, 'en', 'literals.json'))
    he_loc = load_json(os.path.join(HE_DIR, 'loc.json'))
    he_lit = load_json(os.path.join(HE_DIR, 'literals.json'))
    todo = os.path.join(WORK, 'todo')
    shutil.rmtree(todo, ignore_errors=True)
    seen, rows = set(), []
    for k, (nm, en) in sorted(loc.items(), key=lambda kv: kv[1][0]):
        if en.strip() == '' or k in he_loc or en in seen:
            continue
        seen.add(en)
        rows.append({'k': k, 'ctx': nm, 'en': en})
    loc_en = {en for _, en in loc.values()}
    lrows = [{'k': h, 'ctx': v['ctx'], 'en': v['en']} for h, v in sorted(lit.items(), key=lambda kv: (kv[1]['ctx'], kv[1]['en']))
             if h not in he_lit and v['en'] not in loc_en]
    n = 0
    for name, rr, size in (('loc', rows, a.size), ('lit', lrows, a.size + 50)):
        for i in range(0, len(rr), size):
            save_json(os.path.join(todo, f'{name}-{i // size:03d}.json'), rr[i:i + size])
            n += 1
    print(f'{len(rows)} loc texts, {len(lrows)} literals -> {n} batches')


if __name__ == '__main__':
    main()
