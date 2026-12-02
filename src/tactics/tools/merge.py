# 訳をまとめる: text/ja/cNNN.json + text/fixes.json → text/ja.json（[{file, key, ja}] ファイル順）と text/chars.txt
#   python tools/merge.py
import os, json, glob, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from chunk import key_of, SKIP_FILES  # noqa

REPL = {'～': '〜', '－': '−', '—': '―', '–': '―', '“': '「', '”': '」', '‘': '\'', '’': '\'', ' ': ' ', '♥': '♡', '･': '・'}


def clean(s):
    s = ''.join(REPL.get(c, c) for c in s)
    return s.strip()


def main():
    units = json.load(open(os.path.join(ROOT, 'text', 'units.json'), encoding='utf-8'))
    ids = json.load(open(os.path.join(ROOT, 'text', 'ids.json'), encoding='utf-8'))
    tr = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'text', 'ja', 'c*.json'))):
        for k, v in json.load(open(f, encoding='utf-8')).items():
            tr[int(k)] = v
    # 個別の直し: {"id": "訳"} または {"file|key": "訳"}
    fixes = {}
    fp = os.path.join(ROOT, 'text', 'fixes.json')
    if os.path.exists(fp):
        fixes = json.load(open(fp, encoding='utf-8'))
    out, miss = [], 0
    for u in units:
        if u['key'].lower() == 'sentinel' or u['file'] in SKIP_FILES:
            continue
        k = key_of(u['en'])
        fk = u['file'] + '|' + u['key']
        if fk in fixes:
            ja = fixes[fk]
        elif k in ids and str(ids[k]) in fixes:
            ja = fixes[str(ids[k])]
        elif k in ids and ids[k] in tr:
            ja = tr[ids[k]]
        else:
            if k in ids:
                miss += 1
            continue
        if not u['en'].strip():
            continue
        out.append({'file': u['file'], 'key': u['key'], 'ja': clean(ja)})
    json.dump(out, open(os.path.join(ROOT, 'text', 'ja.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    chars = set()
    for e in out:
        chars.update(c for c in e['ja'] if ord(c) >= 0x100)
    hp = os.path.join(ROOT, 'text', 'help_ja.txt')
    if os.path.exists(hp):
        chars.update(c for c in open(hp, encoding='utf-8').read() if ord(c) >= 0x100)
    # よく使う字は訳になくても入れておく（名前の入力などに備える）
    for a, b in ((0x3041, 0x3096), (0x30a1, 0x30fa)):
        chars.update(chr(c) for c in range(a, b + 1))
    chars.update('、。・ー「」『』（）！？…―〜：；＋−×÷＝％＆＊＃＠')
    open(os.path.join(ROOT, 'text', 'chars.txt'), 'w', encoding='utf-8').write(''.join(sorted(chars)))
    print('entries', len(out), 'missing', miss, 'chars', len(chars))


if __name__ == '__main__':
    main()
