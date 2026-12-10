"""Check that files hold none of the game's English text (repo rule: the repo and the pack carry Hebrew only).

    python tools/no_english.py                     every file of the repo (git ls-files; before the repo exists:
                                                   every file but work/, tools/bin/, tools/proxy/target/)
    python tools/no_english.py --rev <commit>      every file of a commit's tree
    python tools/no_english.py --zip <pack.zip>    every text file of a pack

The game's English comes from the install, regenerated into work/en (tools/extract.py, scenes.py): loc.bytes
texts, candidate code literals, scene texts. A hit is a run of 6 words of a game text (case and markup ignored, at
least two of them common English words such as "the", "is") or a whole game text of 4+ words found in a file.
Binary files (fonts, dll, patches) are skipped. Exit 1 on any hit.
"""
import argparse, glob, io, os, random, re, subprocess, sys, zipfile
from common import ROOT, WORK, load_json
EN_DIR = os.path.join(WORK, 'en')

N = 6
WORDS = re.compile(r"[^\W\d_]+")  # letter runs (a Hebrew word breaks an English run)
INV = os.path.join(WORK, 'inventory')


def game_texts():
    """{source: [English text]} of everything the game shows (from work/en, tools/extract.py + scenes.py)."""
    out = {'loc': [e for _, e in load_json(os.path.join(EN_DIR, 'loc.json')).values()],
           'literals': [v['en'] for v in load_json(os.path.join(EN_DIR, 'literals.json')).values()],
           'scenes': [v['en'] for v in load_json(os.path.join(EN_DIR, 'scenes.json')).values()]}
    if not all(out.values()):
        sys.exit('regenerate the English first: tools/il2cpp_xrefs.py, extract.py, scenes.py')
    return out


def words(s):
    return [w.lower() for w in WORDS.findall(re.sub(r'<[^<>]*>|\[\[[\w.]+\|?|\]\]|\\[nrt]', ' ', s))]


# a run counts only with at least two of these: a list of Latin names or titles is not a sentence
STOP = set('the a an of in is was are and to for with on at by his her he she it its from as that has have be '
           'this their they you your will not or'.split())


def shingles(ws):
    out = set()
    for i in range(len(ws) - N + 1):
        run = ws[i:i + N]
        if sum(w in STOP for w in run) >= 2:
            out.add(' '.join(run))
    return out


def tracked(rev=None):
    if rev:
        names = subprocess.run(['git', 'ls-tree', '-r', '--name-only', rev], cwd=ROOT, capture_output=True,
                               text=True, check=True).stdout.splitlines()
        for n in names:
            yield n, subprocess.run(['git', 'show', f'{rev}:{n}'], cwd=ROOT, capture_output=True, check=True).stdout
    elif not os.path.isdir(os.path.join(ROOT, '.git')):  # not its own repo yet: every file but work/, tools/bin/
        for d, dirs, fs in os.walk(ROOT):
            rel = os.path.relpath(d, ROOT).replace(os.sep, '/')
            dirs[:] = [x for x in dirs if not (rel == '.' and x in ('work', '.git')) and not (rel == 'tools' and x == 'bin')
                       and not (rel == 'tools/proxy' and x == 'target')]
            for f in fs:
                p = os.path.join(d, f)
                yield os.path.relpath(p, ROOT), open(p, 'rb').read()
    else:
        names = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
        for n in names:
            p = os.path.join(ROOT, n)
            if os.path.isfile(p):
                yield n, open(p, 'rb').read()


def zipped(path):
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            yield i.filename, z.read(i)


def as_text(b):
    if b[:4] in (b'PK\x03\x04',) or b'\0' in b[:4096]:
        return None  # binary (fonts, dll, nested archives)
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rev')
    ap.add_argument('--zip')
    a = ap.parse_args()
    texts = game_texts()
    index = {}
    exact = set()
    for src, ss in texts.items():
        for s in ss:
            for sh in shingles(words(s)):
                index.setdefault(sh, s)
            ws = words(re.sub(r'#\w+', ' ', s))
            if len(ws) >= 4 and any(w in STOP for w in ws):  # a sentence, not a title or a token list
                exact.add(s)
    files = list(zipped(a.zip) if a.zip else tracked(a.rev))
    hits = scanned = 0
    corpus = []
    for name, b in files:
        t = as_text(b)
        if t is None:
            continue
        scanned += 1
        corpus.append(t)
        found = sorted({index[sh] for sh in shingles(words(t)) if sh in index} | {e for e in exact if e in t})
        for s in found[:5]:
            print(f'HIT {name}: {s[:110]!r}')
        if len(found) > 5:
            print(f'HIT {name}: ... {len(found)} game texts in all')
        hits += len(found)
    print(f'{scanned} text files scanned ({len(files)} files), {len(index)} 6-word runs of game text, {hits} hits')
    sys.exit(1 if hits else 0)


if __name__ == '__main__':
    main()
