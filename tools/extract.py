"""Regenerate the game's English from the user's install into work/en (never committed).

    python tools/extract.py [--game "<install>"]

work/en/loc.json       {key: [key name, English]}  key = table letter + id (tools/locfile.py)
work/en/literals.json  {H(English): {"en", "idx", "ctx": [Class::Method...]}} candidate display literals of
                       the game code (global-metadata.dat; tools/il2cpp_xrefs.py must have run)
work/en/scenes.json    {H(English): {"en", "where": [file:path id:GameObject]}} TextMeshPro default texts with
                       no localization component on their GameObject (tools/scenes.py)
"""
import argparse, json, os, re
from common import DEFAULT_GAME, LOC, METADATA, WORK, H, load_json, save_json
import locfile, metadata

DEBUG = re.compile(r'Banc|Bench|Proof|Diagnos|Debug|Log|Telemetry|OnGUI|Demo|SelfTest|Stats|Releve|Gpu|Lod|Culling|'
                   r'Shader|Vfx|Colliders|Probe|Hovl_|Mobile|Recorder|Editor|Profil|Verif|Valid|Assert|Dump|Trace|'
                   r'Inspect|Mesure|Measure|Bake|Perf|Gizmo|Calibr|Cheat|Console|Exception|Error|Warn|ToString|Refus')
NON_EN = re.compile(r'[^\x00-\x7f’‘…“”–—«»°×²•→←↑↓★☆♥ ]')


def candidate(l):
    if not re.search(r'[A-Za-z]{2}', l) or l.startswith(('KEY_', 'Hidden/', 'Assets/')):
        return False
    if NON_EN.search(l):
        return False
    if ' ' not in l.strip():
        w = l.strip().strip('!?.:…')
        if not (re.fullmatch(r"[A-Z][a-z']+(-[A-Z]?[a-z]+)?", w) or re.fullmatch(r"[A-Z]{2,}[!?]?", w)
                or re.fullmatch(r"#\w+ \S+", l.strip()) or re.fullmatch(r"[A-Z][a-z]+[!?.:]+", l.strip())):
            return False
    if re.search(r'[~$#@%]{4,}|\{0,-|\{\d+:[^}]*\}.*\{\d+:', l):
        return False
    return True


def literals(game):
    md = open(os.path.join(game, METADATA), 'rb').read()
    lits = metadata.literals(md)
    refs = load_json(os.path.join(WORK, 'inventory', 'literal_refs.json'))
    assert len(refs) == len(lits), 'run tools/il2cpp_xrefs.py first'
    out = {}
    for i, (l, r) in enumerate(zip(lits, refs)):
        game_refs = [x.lstrip('~').split('|', 1)[1] for x in r if x.lstrip('~').startswith('Assembly-CSharp')]
        if not game_refs or not candidate(l):
            continue
        if all(DEBUG.search(x) for x in game_refs):
            continue
        out[H(l)] = {'en': l, 'idx': i, 'ctx': sorted(set(game_refs))[:6]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=DEFAULT_GAME)
    a = ap.parse_args()
    en = os.path.join(WORK, 'en')
    loc = locfile.entries(os.path.join(a.game, LOC))
    save_json(os.path.join(en, 'loc.json'), {k: list(v) for k, v in loc.items()})
    lit = literals(a.game)
    save_json(os.path.join(en, 'literals.json'), lit)
    print(f'loc {len(loc)} ({len(set(v[1] for v in loc.values()))} unique), literals {len(lit)}')


if __name__ == '__main__':
    main()
