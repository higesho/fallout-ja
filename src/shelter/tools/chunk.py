# ext/terms_live.txt（試験版の export で書き出した 名前<TAB>英語）→ 翻訳用チャンク text/chunks/cNNN.json と text/ids.json
#   python tools/chunk.py [MAXCHARS]
# 同じ英文は 1 回だけ訳す（id は英文ごと）。表の順（クエストごと・種類ごと）に並べ、なるべく同じ前置きの途中で切らない。
import os, json, sys, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def load_terms():
    rows = []
    for line in open(os.path.join(ROOT, 'ext', 'terms_live.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if '\t' not in line:
            continue
        k, v = line.split('\t', 1)
        rows.append((k, v))
    return rows


def group_of(key):
    # QuestLoc_<クエスト>_... はクエストごと、それ以外は最初の部分ごと
    p = key.split('_')
    if p[0] == 'QuestLoc' and len(p) > 2:
        return '_'.join(p[:3]) if p[1] in ('ENC', 'INS', 'BOS', 'NV', 'NVA', 'NVB') else '_'.join(p[:2])
    return p[0]


def wanted(en):
    return bool(re.search(r'[A-Za-z]{2,}', en))


def main():
    maxc = int(sys.argv[1]) if len(sys.argv) > 1 else 7000
    rows = load_terms()
    ids, order = {}, []
    for k, en in rows:
        if not wanted(en):
            continue
        if en not in ids:
            ids[en] = len(ids) + 1
            order.append((group_of(k), k, en))
    json.dump(ids, open(os.path.join(ROOT, 'text', 'ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    out = os.path.join(ROOT, 'text', 'chunks')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    groups = []
    for g, key, en in order:
        if not groups or groups[-1][0] != g:
            groups.append((g, []))
        groups[-1][1].append({'id': ids[en], 'key': key, 'en': en})
    chunks, cur, size = [], [], 0
    for g, us in groups:
        n = sum(len(u['en']) for u in us)
        if cur and size + n > maxc:
            chunks.append(cur); cur, size = [], 0
        for u in us:
            if cur and size + len(u['en']) > maxc * 1.2:
                chunks.append(cur); cur, size = [], 0
            cur.append(u)
            size += len(u['en'])
    if cur:
        chunks.append(cur)
    for i, c in enumerate(chunks, 1):
        json.dump(c, open(os.path.join(out, 'c%03d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sizes = [sum(len(u['en']) for u in c) for c in chunks]
    print(len(ids), 'units', len(chunks), 'chunks', 'max', max(sizes), 'min', min(sizes))


if __name__ == '__main__':
    main()
