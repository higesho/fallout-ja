# 日本語フォントの PNG（東雲フォント）を作る
#   python tools/make_font.py            text/chars.txt の字で build/fontpng/*.png と build/chars.bin を作る
# ゲームのフォント PNG と同じ形: 1 行目の色が (255,0,255) の所が字の区切り、字は白＋アルファ
import os, sys, struct
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PAGE = 256

# 元のフォント → (東雲 BDF, 帯の高さ, 字を置く縦位置, 縁取り)
FONTS = {
    'fnt_monitor': ('shnmk12', 12, 0, False),
    'fnt_lite': ('shnmk12', 12, 0, False),
    'fnt_monitor_outline': ('shnmk12', 14, 1, True),
    'fnt_medium': ('shnmk16', 18, 1, False),
    'fnt_large': ('shnmk16b', 28, 6, False),
    'fnt_tallthin': ('shnmk16b', 31, 6, False),
    # 高さ 10〜11 ドットに切り抜かれる欄（キャラクター作成のスキル一覧など）用の小さい字（美咲ゴシック第2）
    'fnt_monitor_s': ('misaki_gothic_2nd', 10, 1, False),
    'fnt_lite_s': ('misaki_gothic_2nd', 10, 1, False),
}


def load_bdf(name):
    path = os.path.join(ROOT, 'font', name + '.bdf')
    glyphs = {}
    asc = None
    cur = None
    rows = None
    uni = False
    for line in open(path, encoding='latin-1'):
        t = line.split()
        if not t:
            continue
        if t[0] == 'CHARSET_REGISTRY' and 'ISO10646' in line:
            uni = True
        elif t[0] == 'FONT_ASCENT':
            asc = int(t[1])
        elif t[0] == 'FONTBOUNDINGBOX' and asc is None:
            fbb = [int(x) for x in t[1:]]
        elif t[0] == 'ENCODING':
            code = int(t[1])
            hi, lo = code >> 8, code & 0xff
            try:
                ch = chr(code) if uni or not hi else bytes([hi | 0x80, lo | 0x80]).decode('euc_jp')
            except UnicodeDecodeError:
                ch = None
            cur = {'ch': ch}
        elif t[0] == 'DWIDTH' and cur is not None:
            cur['dw'] = int(t[1])
        elif t[0] == 'BBX' and cur is not None:
            cur['bbx'] = [int(x) for x in t[1:]]
        elif t[0] == 'BITMAP' and cur is not None:
            rows = []
        elif t[0] == 'ENDCHAR' and cur is not None:
            cur['rows'] = rows
            if cur['ch'] and len(cur['ch']) == 1:
                glyphs[cur['ch']] = cur
            cur = rows = None
        elif rows is not None:
            rows.append(int(t[0], 16))
    if asc is None:
        asc = fbb[1] + fbb[3]
    return glyphs, asc


def glyph_image(g, asc, height, top, outline):
    w, h, xo, yo = g['bbx']
    adv = g.get('dw', w)
    pad = 1 if outline else 0
    # ゲームは次の区切りの列まで字の幅に含めるので、どの字も左端の列は空けておく
    nbytes = (w + 7) // 8
    cols = [x for x in range(w) if any(bits >> (nbytes * 8 - 1 - x) & 1 for bits in g['rows'])]
    if cols and xo + cols[0] + pad < 1:
        xo = 1 - cols[0] - pad
    cw = max(adv + 2 * pad, (xo + cols[-1] + 1 + pad) if cols else 0)
    im = Image.new('L', (cw, height), 0)
    nbytes = (w + 7) // 8
    y0 = top + pad + (asc - (yo + h))
    for r, bits in enumerate(g['rows']):
        for x in range(w):
            if bits >> (nbytes * 8 - 1 - x) & 1:
                px, py = pad + xo + x, y0 + r
                if 0 <= px < cw and 0 <= py < height:
                    im.putpixel((px, py), 255)
    if not outline:
        return im, None
    # 縁取り: 字の周り 1 ドットを黒にする（色の帯と、アルファの帯を別に返す）
    col = Image.new('L', (cw, height), 0)
    al = Image.new('L', (cw, height), 0)
    src = im.load()
    for y in range(height):
        for x in range(cw):
            if src[x, y]:
                al.putpixel((x, y), 255)
                col.putpixel((x, y), 255)
            elif any(0 <= x + dx < cw and 0 <= y + dy < height and src[x + dx, y + dy]
                     for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                al.putpixel((x, y), 255)
    return al, col


def build(chars):
    out = os.path.join(ROOT, 'build', 'fontpng')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    cache = {}
    missing = set()
    for stem, (bdf, height, top, outline) in FONTS.items():
        if bdf not in cache:
            cache[bdf] = load_bdf(bdf)
        glyphs, asc = cache[bdf]
        for p in range(0, len(chars), PAGE):
            cells = []
            for ch in chars[p:p + PAGE]:
                g = glyphs.get(ch) or glyphs.get('〓')
                if ch not in glyphs:
                    missing.add(ch)
                cells.append(glyph_image(g, asc, height, top, outline))
            width = sum(c[0].size[0] for c in cells) + 1
            img = Image.new('RGBA', (width, height), (255, 255, 255, 0))
            x = 0
            for al, col in cells:
                for yy in range(height):
                    for xx in range(al.size[0]):
                        a = al.getpixel((xx, yy))
                        if a:
                            v = 255 if col is None else col.getpixel((xx, yy))
                            img.putpixel((x + xx, yy), (v, v, v, a))
                img.putpixel((x, 0), (255, 0, 255, 0))   # 区切り（その位置の点は消える）
                x += al.size[0]
            img.putpixel((x, 0), (255, 0, 255, 0))
            img.save(os.path.join(out, '%s_%d.png' % (stem, p // PAGE)))
    open(os.path.join(ROOT, 'build', 'chars.bin'), 'wb').write(b''.join(struct.pack('<H', ord(c)) for c in chars))
    if missing:
        print('東雲に無い字:', ''.join(sorted(missing)))
    print('chars', len(chars), 'pages', (len(chars) + PAGE - 1) // PAGE)


if __name__ == '__main__':
    chars = open(os.path.join(ROOT, 'text', 'chars.txt'), encoding='utf-8').read()
    chars = sorted(set(c for c in chars if ord(c) >= 0x100))
    build(chars)
