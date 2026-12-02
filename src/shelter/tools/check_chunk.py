# 訳したチャンクを調べる:  python -X utf8 tools/check_chunk.py cNNN [cNNN..]   （all で全部）
#   text/chunks/cNNN.json（英語）と text/ja/cNNN.json（{"id": "日本語", ...}）を比べる
import sys, os, json, re, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BS = chr(92)
PARAM = re.compile(r'\{\d+\}')                                   # {0} {1}: 値が入る。そのまま
BRACE = re.compile(r'\{(?!\d+\})[^{}]*\}')                       # {DWELLER} など: 強調。中身は訳す
COLOR = re.compile(r'\[(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8}|-|/?[bius]|/?sub|/?sup|c|/c|/url|url=[^\]]*)\]')
BUTTON = re.compile(r'\[(?:A|B|X|Y|LB|RB|LT|RT|LS|RS|L1|R1|L2|R2|L3|R3|DL|DR|DU|DD|PL|PR|PU|PD|START|SELECT|ZL|ZR|L|R|ZL|PLUS|MINUS|SQUARE|TRIANGLE|CIRCLE|CROSS|OPTIONS)\]')
HTML = re.compile(r'<[^<>]{1,200}>')   # <Sigh> などのト書き: 中身は訳す。数だけそろえる


def check(name, quiet=False):
    src = json.load(open(os.path.join(ROOT, 'text', 'chunks', name + '.json'), encoding='utf-8'))
    p = os.path.join(ROOT, 'text', 'ja', name + '.json')
    if not os.path.exists(p):
        print(name, 'NO OUTPUT')
        return 1
    try:
        ja = json.load(open(p, encoding='utf-8'))
    except Exception as e:
        print(name, 'BAD JSON', e)
        return 1
    errs = 0

    def err(i, msg, j=''):
        nonlocal errs
        errs += 1
        if not quiet:
            print(name, i, msg, '|', (j or '')[:90])

    for u in src:
        i, en = str(u['id']), u['en']
        j = ja.get(i)
        if j is None:
            err(i, 'MISSING')
            continue
        if not isinstance(j, str):
            err(i, 'not a string')
            continue
        if sorted(PARAM.findall(en)) != sorted(PARAM.findall(j)):
            err(i, 'PARAM %s -> %s' % (PARAM.findall(en), PARAM.findall(j)), j)
        if len(BRACE.findall(en)) != len(BRACE.findall(j)):
            err(i, 'BRACE {..} %d -> %d' % (len(BRACE.findall(en)), len(BRACE.findall(j))), j)
        if j.count('{') != j.count('}'):
            err(i, 'BRACE not paired', j)
        ce = sorted(c.lower() for c in COLOR.findall(en))
        cj = sorted(c.lower() for c in COLOR.findall(j))
        if ce != cj:
            err(i, 'COLOR %s -> %s' % (ce, cj), j)
        if sorted(BUTTON.findall(en)) != sorted(BUTTON.findall(j)):
            err(i, 'BUTTON %s -> %s' % (BUTTON.findall(en), BUTTON.findall(j)), j)
        if len(HTML.findall(en)) != len(HTML.findall(j)):
            err(i, 'ANGLE <..> %d -> %d' % (len(HTML.findall(en)), len(HTML.findall(j))), j)
        if en.count(BS + 'n') != j.count(BS + 'n'):
            err(i, 'NEWLINES \\n %d -> %d' % (en.count(BS + 'n'), j.count(BS + 'n')), j)
        if '\n' in j or '\r' in j or '\t' in j:
            err(i, 'real line break or tab (use the two characters \\n)', j)
        if re.search(r'[ｦ-ﾟ]', j):
            err(i, 'half-width katakana', j)
        if re.search(r'[\U00010000-\U0010ffff①-⓿☀-♩♫-➿]', j):   # ♪ は使ってよい
            err(i, 'emoji or special symbol', j)
        if j != j.strip() and en == en.strip():
            err(i, 'leading/trailing space', j)
        if not re.search(r'[぀-ヿ一-鿿]', j) and re.search(r'[a-z]{3,} [a-z]{2,} [a-z]{3,}', en):
            err(i, 'UNTRANSLATED', j)
    extra = set(ja) - {str(u['id']) for u in src}
    if extra:
        print(name, 'unknown ids', sorted(extra)[:10])
        errs += 1
    print(name, 'OK' if not errs else '%d problems' % errs, '(%d/%d)' % (len([u for u in src if str(u['id']) in ja]), len(src)))
    return errs


if __name__ == '__main__':
    names = sys.argv[1:]
    if names == ['all']:
        names = sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, 'text', 'chunks', 'c*.json')))
        total = sum(1 for n in names if check(n, quiet=True))
        print('chunks with problems:', total)
    else:
        for n in names:
            check(n)
