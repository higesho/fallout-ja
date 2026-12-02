# 用語のゆれを調べる: 英語がそのまま用語集の見出し語になっている短い文字列の訳が、用語集の訳語と同じか
#   python -X utf8 tools/check_terms.py
import os, json, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def glossary():
    g = {}
    for line in open(os.path.join(ROOT, 'text', 'glossary.md'), encoding='utf-8'):
        if not line.startswith('|') or line.startswith('|---') or line.startswith('| 英語'):
            continue
        cols = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cols) < 2:
            continue
        ens = [e.strip() for e in cols[0].split(' / ')]
        jas = [j.strip() for j in cols[1].split(' / ')]
        for i, e in enumerate(ens):
            j = jas[i] if len(jas) == len(ens) else jas[0]
            if e and j:
                g[e.lower()] = j
    return g


def main():
    g = glossary()
    ja = json.load(open(os.path.join(ROOT, 'text', 'ja.json'), encoding='utf-8'))
    units = json.load(open(os.path.join(ROOT, 'text', 'units.json'), encoding='utf-8'))
    en = {(u['file'], u['key']): u['en'] for u in units}
    bad = 0
    for e in ja:
        s = en.get((e['file'], e['key']), '').strip()
        k = re.sub(r'~', '', s).lower()
        if k in g and g[k] != e['ja'] and g[k] not in e['ja']:
            print('%s|%s  %r -> %s  (用語集: %s)' % (e['file'], e['key'], s, e['ja'], g[k]))
            bad += 1
    print('mismatch', bad)


if __name__ == '__main__':
    main()
