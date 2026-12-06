# 字幕の改行位置を一覧する（gen_moviesub.py の wrap を使う）: python -X utf8 tools/show_wrap.py
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_moviesub import wrap, ROOT
for m in json.load(open(os.path.join(ROOT, 'text', 'movies.json'), encoding='utf-8'))['movies']:
    for t0, t1, ja, en in m['subs']:
        s = wrap(m['name'], ja)
        if chr(10) in s:
            print(m['name'], t0, s.replace(chr(10), ' / '))
