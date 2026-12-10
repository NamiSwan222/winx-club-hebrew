"""Merge translator output work/done/*.json into translation/he/: python tools/merge.py

loc-NNN (and the review pass story-N-edit): {loc key: Hebrew}; the Hebrew goes to every loc key with the same English (translation/he/loc.json,
{key: Hebrew}; key = table letter + 8 hex id, no English). lit-NNN: {H(English): Hebrew | null} into
translation/he/literals.json. An existing entry is overwritten only by a later done file (sorted by name).
"""
import glob, os
from common import HE_DIR, WORK, load_json, save_json


def main():
    loc_en = load_json(os.path.join(WORK, 'en', 'loc.json'))
    by_en = {}
    for k, (_, en) in loc_en.items():
        by_en.setdefault(en, []).append(k)
    he_loc = load_json(os.path.join(HE_DIR, 'loc.json'))
    he_lit = load_json(os.path.join(HE_DIR, 'literals.json'))
    n = m = 0
    # first translations, then the review pass (*-edit.json) on top
    for p in sorted(glob.glob(os.path.join(WORK, 'done', '*.json')), key=lambda p: (p.endswith('-edit.json'), p)):
        d = load_json(p)
        if os.path.basename(p).startswith(('loc', 'story')):
            for k, he in d.items():
                if he is None or k not in loc_en:
                    continue
                # a first translation goes to every key with the same English; an edit file (*-edit.json,
                # the review pass) may set one key apart when a line needs other wording in its context
                edit = p.endswith('-edit.json')
                for k2 in by_en[loc_en[k][1]]:
                    if k2 == k or not edit:
                        he_loc[k2] = he
                n += 1
        else:
            he_lit.update(d)
            m += len(d)
    save_json(os.path.join(HE_DIR, 'loc.json'), dict(sorted(he_loc.items())))
    save_json(os.path.join(HE_DIR, 'literals.json'), dict(sorted(he_lit.items())))
    print(f'loc: {n} merged, {len(he_loc)}/{len(loc_en)} keys; literals: {m} merged, {len(he_lit)} total')


if __name__ == '__main__':
    main()
