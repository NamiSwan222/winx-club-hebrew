"""Add Hebrew letters to the game's TrueType fonts (TextMeshPro dynamic font sources).

    add_hebrew(ttf_bytes, hebrew_ttf_path) -> new ttf bytes

The glyphs for U+0590-05FF and U+FB1D-FB4F come from our Hebrew font (Varela Round, OFL), decomposed and scaled
to the target's units per em, with their advance widths; every Unicode cmap subtable of the target maps them. The
target's own glyphs are untouched. Only for glyf (TrueType) fonts; CFF fonts (Marvin) are left alone: their text
gets Hebrew through the TMP global fallback (NotoSansThai SDF, which we extend).
"""
import io
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

RANGES = [(0x0590, 0x05FF), (0xFB1D, 0xFB4F)]


def add_hebrew(data, he_path):
    t = TTFont(io.BytesIO(data))
    assert 'glyf' in t, 'TrueType outlines only'
    he = TTFont(he_path)
    hcmap = he.getBestCmap()
    hgs = he.getGlyphSet()
    scale = t['head'].unitsPerEm / he['head'].unitsPerEm
    glyf, hmtx = t['glyf'], t['hmtx']
    order = list(t.getGlyphOrder())
    added = {}
    for cp, gname in sorted(hcmap.items()):
        if not any(a <= cp <= b for a, b in RANGES):
            continue
        new = f'he_{cp:04X}'
        if new not in added.values():
            rec = DecomposingRecordingPen(hgs)
            hgs[gname].draw(rec)
            pen = TTGlyphPen(None)
            rec.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
            g = pen.glyph()
            glyf.glyphs[new] = g
            order.append(new)
            g.recalcBounds(glyf)
            hmtx.metrics[new] = (round(hgs[gname].width * scale), getattr(g, 'xMin', 0))
        added[cp] = new
    t.setGlyphOrder(order)
    glyf.glyphOrder = order
    for st in t['cmap'].tables:
        if st.isUnicode():
            for cp, g in added.items():
                if cp <= 0xFFFF or st.format in (12, 13):
                    st.cmap[cp] = g
    t['maxp'].numGlyphs = len(order)
    for tag in ('hdmx', 'LTSH', 'VDMX', 'DSIG'):
        if tag in t:
            del t[tag]
    out = io.BytesIO()
    t.save(out)
    return out.getvalue(), len(added)
