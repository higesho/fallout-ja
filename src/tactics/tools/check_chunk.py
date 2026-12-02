# 訳したチャンクを調べる:  python -X utf8 tools/check_chunk.py cNNN [cNNN..]
#   text/chunks/cNNN.json（英語）と text/ja/cNNN.json（{"id": "日本語", ...}）を比べる
import sys, os, json, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BS = chr(92)
SPEC = re.compile(r'%[-+#0]*\d*(?:\.\d+)?[dsciuxXf%]')
TOK = re.compile(r'<[A-Za-z][A-Za-z0-9_+\-:,]*>')
# 日本語で省いてよいトークン（彼・彼女などの代名詞）
OPTIONAL = re.compile(r'<sex1?_[a-z0-9]+>')
# 中身を訳してよい擬音のトークン
SOUND = {'<cough>', '<groan>', '<sob>'}


def displayable(ch):
    if ord(ch) < 0x80:
        return True
    try:
        b = ch.encode('euc_jp')
    except UnicodeEncodeError:
        return False
    return len(b) == 2 and b[0] not in (0x8e, 0x8f)


def check(name, quiet=False):
    groups = json.load(open(os.path.join(ROOT, 'text', 'chunks', name + '.json'), encoding='utf-8'))
    src = [u for g in groups for u in g['units']]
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
            print(name, i, msg, '|', (j or '')[:80])

    for u in src:
        i, en = str(u['id']), u['en']
        j = ja.get(i)
        if j is None:
            err(i, 'MISSING')
            continue
        if not isinstance(j, str):
            err(i, 'not a string')
            continue
        if SPEC.findall(en) != SPEC.findall(j):
            err(i, 'SPEC %s -> %s' % (SPEC.findall(en), SPEC.findall(j)), j)
        te = sorted(t for t in TOK.findall(en) if not OPTIONAL.fullmatch(t) and t not in SOUND)
        tj = sorted(t for t in TOK.findall(j) if not OPTIONAL.fullmatch(t) and t not in SOUND)
        if te != tj:
            err(i, 'TOKEN %s -> %s' % (te, tj), j)
        for t in OPTIONAL.findall(j):
            if t not in en:
                err(i, 'TOKEN %s not in English' % t, j)
        if en.count(BS + 'n') != j.count(BS + 'n'):
            err(i, 'NEWLINES \\n %d -> %d' % (en.count(BS + 'n'), j.count(BS + 'n')), j)
        if '\n' in j or '\r' in j:
            err(i, 'real line break (use the two characters \\n)', j)
        if en.count('~') != j.count('~'):
            err(i, 'TILDE ~ %d -> %d' % (en.count('~'), j.count('~')), j)
        if '{' in j or '}' in j:
            err(i, 'BRACE { } not allowed', j)
        for ch in j:
            if not displayable(ch):
                err(i, 'CHAR not displayable: %r (U+%04X)' % (ch, ord(ch)), j)
                break
        if re.search(r'[ｦ-ﾟ]', j):
            err(i, 'half-width katakana', j)
        if not re.search(r'[぀-ヿ一-鿿]', j) and re.search(r'[a-z]{3,} [a-z]{2,} [a-z]{3,}', en) and j.strip() == en.strip():
            err(i, 'UNTRANSLATED', j)
    extra = set(ja) - {str(u['id']) for u in src}
    if extra:
        print(name, 'unknown ids', sorted(extra)[:10])
        errs += 1
    print(name, 'OK' if not errs else '%d problems' % errs, '(%d/%d)' % (len([u for u in src if str(u['id']) in ja]), len(src)))
    return errs


if __name__ == '__main__':
    bad = 0
    for n in sys.argv[1:]:
        bad += check(n) > 0
    sys.exit(1 if bad else 0)
