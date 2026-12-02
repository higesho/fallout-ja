# text/units.json → 翻訳用チャンク text/chunks/cNNN.json と text/ids.json
#   python tools/chunk.py [MAXCHARS]
# 同じ英文は 1 回だけ訳す（id は英文ごと）。ファイル順に並べ、ファイルの途中ではなるべく切らない。
# 本文中の実際の改行（ファイル上の折り返し）は空白 1 つにまとめる（ゲームの改行は \n の記号）。
import os, json, sys, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SKIP_FILES = {'locale/game/multiplayer_maps.txt'}


def norm(en):
    return re.sub(r'[ \t]*\r?\n[ \t]*', ' ', en)


def key_of(en):
    return norm(en).strip()


def main():
    maxc = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
    units = json.load(open(os.path.join(ROOT, 'text', 'units.json'), encoding='utf-8'))
    ids = {}
    order = []
    for u in units:
        if u['file'] in SKIP_FILES:
            continue
        k = key_of(u['en'])
        if not re.search(r'[A-Za-z]', k):
            continue      # 記号や数字だけ・空は訳さない
        if k not in ids:
            ids[k] = len(ids) + 1
            order.append((u['file'], u['key'], k))
    json.dump(ids, open(os.path.join(ROOT, 'text', 'ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    out = os.path.join(ROOT, 'text', 'chunks')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))
    files = []
    for fn, key, en in order:
        if not files or files[-1][0] != fn:
            files.append((fn, []))
        files[-1][1].append({'id': ids[en], 'key': key, 'en': en})
    chunks, cur, size = [], [], 0
    for fn, us in files:
        n = sum(len(u['en']) for u in us)
        if cur and size + n > maxc:
            chunks.append(cur); cur, size = [], 0
        for u in us:
            if cur and size + len(u['en']) > maxc * 1.2:
                chunks.append(cur); cur, size = [], 0
            if not cur or cur[-1]['file'] != fn:
                cur.append({'file': fn, 'units': []})
            cur[-1]['units'].append(u)
            size += len(u['en'])
    if cur:
        chunks.append(cur)
    for i, c in enumerate(chunks, 1):
        json.dump(c, open(os.path.join(out, 'c%03d.json' % i), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sizes = [sum(len(u['en']) for g in c for u in g['units']) for c in chunks]
    print(len(ids), 'units', len(chunks), 'chunks', 'max', max(sizes), 'min', min(sizes))


if __name__ == '__main__':
    main()
