# 翻訳単位を抜き出す: text/units.json
# ゲームはバラのファイル（core/locale/...）を bos より先に読むので、バラがあればそちらを使う
import re, os, json, glob, zipfile, collections
GAME = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CORE = os.path.join(GAME, 'core')
SKIP = {'locale/game/copy of items.txt', 'locale/game/badwords.txt'}
RX = re.compile(r'(?m)^[ \t]*\{?([A-Za-z0-9_.\-]+)\}?[ \t]*=[ \t\r\n]*\{(.*?)\}', re.S)
BS = chr(92)


def decode(b):
    if b[:2] == b'\xff\xfe':
        return b[2:].decode('utf-16-le')
    return b.decode('cp1252')


def norm(p):
    return p.lower().replace(BS, '/')


def files():
    out = {}
    for bos in sorted(glob.glob(os.path.join(CORE, '*.bos'))):
        z = zipfile.ZipFile(bos)
        for n in z.namelist():
            ln = norm(n)
            if ln.startswith('locale/') and ln.endswith('.txt') and ln not in SKIP:
                out[ln] = decode(z.read(n))
    for f in glob.glob(os.path.join(CORE, 'locale', '**', '*.txt'), recursive=True):
        ln = norm(os.path.relpath(f, CORE))
        if ln not in SKIP:
            out[ln] = decode(open(f, 'rb').read())
    return out


def parse(s):
    # 行コメントを消してから探す（位置はずらさない）
    s2 = re.sub(r'//[^\n]*', lambda m: ' ' * len(m.group()), s)
    return [(m.group(1), s[m.start(2):m.end(2)]) for m in RX.finditer(s2)]


if __name__ == '__main__':
    fs = files()
    units = []
    for fn in sorted(fs):
        for k, v in parse(fs[fn]):
            if k.lower() == 'sentinel':   # 読み込み確認用（値が ! でないと止まる）
                continue
            units.append({'file': fn, 'key': k, 'en': v})
    out = os.path.join(os.path.dirname(__file__), '..', 'text', 'units.json')
    json.dump(units, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    uniq = collections.OrderedDict()
    for u in units:
        if u['en'].strip():
            uniq.setdefault(u['en'].strip(), 0)
    print('files', len(fs), 'units', len(units), 'unique', len(uniq), 'chars', sum(len(x) for x in uniq))
    per = collections.Counter()
    for u in units:
        per[u['file']] += len(u['en'])
    for f, n in per.most_common():
        print(n, f)
