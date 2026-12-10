"""Catch shifted rows in translator output: python tools/align_check.py [batch ...]

For each row: end punctuation class (? ! . … none), digits, and length ratio (Hebrew/English chars). A batch
whose rows were paired by position after a skipped line shows a run of disagreeing neighbours; the tool prints
the mismatch rate per batch and the longest run of consecutive suspicious rows.
"""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def end(s):
    s = re.sub(r'<[^>]*>|\s', '', s)
    return '?' if s.endswith('?') else '!' if s.endswith('!') else '.' if s.endswith(('.', '…')) else ''


def bad(en, he):
    if he is None:
        return False
    r = len(he) / max(1, len(en))
    return (end(en) != end(he) and len(en) > 12) or sorted(re.findall(r'\d+', en)) != sorted(re.findall(r'\d+', he)) or not 0.35 < r < 2.2 and len(en) > 25


names = sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, 'work', 'done', 'loc-*.json')))
for b in names:
    todo = json.load(open(os.path.join(ROOT, 'work', 'todo', b + '.json'), encoding='utf-8'))
    done = json.load(open(os.path.join(ROOT, 'work', 'done', b + '.json'), encoding='utf-8'))
    flags = [bad(r['en'], done.get(r['k'])) for r in todo]
    run = best = 0
    for f in flags:
        run = run + 1 if f else 0
        best = max(best, run)
    print(f'{b}: {sum(flags)}/{len(flags)} suspicious, longest run {best}')
