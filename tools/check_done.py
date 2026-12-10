"""Check translator output: python tools/check_done.py [work/done/<batch>.json ...]  (default: all)

For each work/done/X.json against work/todo/X.json: every key answered, the Hebrew keeps the same rich-text tags,
{N} holes, #Tokens, <sprite> tags and line-break counts, and contains Hebrew letters (null is allowed only for lit-
batches). Prints problems; exit 1 if any.
"""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOK = re.compile(r'<[^>]+>|\{\d+(?::[^}]*)?\}|#[A-Za-z][A-Za-z0-9]*|\n|\n')


def toks(s):
    return sorted(t.lower() if t.startswith('<') else t for t in TOK.findall(s))


def check(done_path):
    name = os.path.basename(done_path)
    todo = json.load(open(os.path.join(ROOT, 'work', 'todo', name), encoding='utf-8'))
    try:
        done = json.load(open(done_path, encoding='utf-8'))
    except Exception as e:
        return [f'{name}: bad JSON: {e}']
    errs = []
    for r in todo:
        k, en = r['k'], r['en']
        if k not in done:
            errs.append(f'{name} {k}: missing')
            continue
        he = done[k]
        if he is None:
            if name.startswith('loc'):
                errs.append(f'{name} {k}: null not allowed in loc')
            continue
        if not isinstance(he, str):
            errs.append(f'{name} {k}: not a string'); continue
        if toks(en) != toks(he):
            errs.append(f'{name} {k}: tags/tokens differ: {toks(en)} vs {toks(he)}')
        if re.search('[A-Za-z]', en) and not re.search('[\u05d0-\u05ea]', he) and not re.fullmatch(r'[\W\d]*|[A-Z0-9 .:!?-]{1,6}', en):
            errs.append(f'{name} {k}: no Hebrew letters')
    return errs


def main():
    paths = sys.argv[1:] or sorted(p for p in glob.glob(os.path.join(ROOT, 'work', 'done', '*.json')) if not p.endswith('-edit.json'))
    errs = [e for p in paths for e in check(p)]
    for e in errs:
        print(e)
    print(f'{len(paths)} files, {len(errs)} problems')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
