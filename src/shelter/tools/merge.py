# 訳をまとめて DLL に入れる表 build/ja.txt.gz（名前<TAB>日本語、改行は \n の 2 文字）を作る
#   python -X utf8 tools/merge.py
# text/fixes.json（{"名前": "日本語"}）があれば、それで上書きする。
import os, json, glob, gzip

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def main():
    ids = json.load(open(os.path.join(ROOT, 'text', 'ids.json'), encoding='utf-8'))
    ja = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'text', 'ja', 'c*.json'))):
        for k, v in json.load(open(f, encoding='utf-8')).items():
            ja[int(k)] = v
    fixes = {}
    fp = os.path.join(ROOT, 'text', 'fixes.json')
    if os.path.exists(fp):
        fixes = json.load(open(fp, encoding='utf-8'))
    out, miss = [], 0
    for line in open(os.path.join(ROOT, 'ext', 'terms_live.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if '\t' not in line:
            continue
        key, en = line.split('\t', 1)
        v = fixes.get(key)
        if v is None:
            i = ids.get(en)
            if i is None:
                continue
            v = ja.get(i)
            if v is None:
                miss += 1
                continue
        out.append(key + '\t' + v.replace('\t', ' '))
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    data = ('\n'.join(out) + '\n').encode('utf-8')
    open(os.path.join(ROOT, 'build', 'ja.txt.gz'), 'wb').write(gzip.compress(data, 9))
    print(len(out), 'terms,', miss, 'missing,', len(fixes), 'fixes,', len(data), 'bytes')


if __name__ == '__main__':
    main()
