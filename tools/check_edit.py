"""Check an edit file of the review pass: python tools/check_edit.py work/done/<name>-edit.json

Every key must be a loc key; the Hebrew keeps the English's tags, {N} holes, #Tokens and line breaks
(same rule as check_done.py) and has Hebrew letters.
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_done import toks

en = json.load(open(os.path.join(ROOT, 'work', 'en', 'loc.json'), encoding='utf-8'))
errs = []
for p in sys.argv[1:]:
    d = json.load(open(p, encoding='utf-8'))
    for k, he in d.items():
        if k not in en:
            errs.append(f'{k}: not a loc key'); continue
        e = en[k][1]
        if not isinstance(he, str) or toks(e) != toks(he):
            errs.append(f'{k}: tags/tokens differ: {toks(e)} vs {toks(he) if isinstance(he, str) else he}')
        elif he != e and not re.search('[\u05d0-\u05ea]', he):  # an unchanged copy is allowed (width strings, tokens)
            errs.append(f'{k}: no Hebrew letters')
for e in errs:
    print(e)
print(f'{len(errs)} problems')
sys.exit(1 if errs else 0)
