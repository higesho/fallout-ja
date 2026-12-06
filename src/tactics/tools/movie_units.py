# words.json -> work/movie/units.json {name: [[t0_ms, t1_ms, en], ...]} (sentence-sized subtitle units)
import os, json, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
W = json.load(open(os.path.join(ROOT, 'work', 'movie', 'words.json'), encoding='utf-8'))
# hand fixes: word index -> replacement ('' drops the word: ASR repeats/orphans); punctuation for unpunctuated runs
FIX = {
    'end_a': {130: '', 376: ' remains.', 377: ' What', 386: ' original,', 387: ' knowledge-hoarding', 388: '', 391: ' Steel?',
              392: ' The', 407: ' past,', 416: ' balance.', 417: ' But', 428: ' hero.'},
    'end_c': {55: '', 174: '', 288: ''},
    'end_d': {64: ''},
    'ss00': {57: '', 116: '', 188: '', 574: ''},
    'ss02': {0: ' The', 1: " Brotherhood's", 9: ' numbers,', 18: ' goal.', 19: ' The', 24: ' now.', 25: ' Leaving', 28: ' behind,',
             29: ' the', 39: ' the', 40: ' Belt.', 41: ' It', 57: ' before.', 58: ' Those', 73: ' determination.', 74: ' These',
             84: ' wasteland.', 85: ' Pressuring', 98: ' easy.', 99: ' Many', 110: ' people.', 111: ' Some', 114: ' expected.',
             115: ' While', 119: ' dangerous,', 137: ' elders.', 138: ' They', 155: ' apart.', 156: ' Old', 176: ' region.',
             177: ' If', 180: ' located,', 204: ' intended.', 205: ''},
    'ss03': {66: '', 140: ''},
    'ss05': {66: ' Supposedly', 67: ' representing', 70: ' society,', 81: ' Calculator,', 85: ' network.', 86: ' The', 102: ' war,',
             114: ' world.', 115: ' But', 116: ' first,', 122: ' land,', 132: ''},
}
for k, fx in FIX.items():
    ws = W[k]
    for i, t in fx.items():
        ws[i] = ws[i][:2] + [t]
    W[k] = [w for w in ws if w[2]]


def split(cur):
    dur = cur[-1][1] - cur[0][0]
    n = len(''.join(x[2] for x in cur))
    if (dur <= 6.5 and n <= 90) or len(cur) < 4:
        return [cur]
    best, bi = None, 0
    for i in range(2, len(cur) - 1):
        left = len(''.join(x[2] for x in cur[:i]))
        score = abs(left - n / 2) / n
        t = cur[i - 1][2].strip()
        if t.endswith((',', ';', ':', '--')): score -= 0.25
        elif cur[i][2].strip().lower() in ('and', 'but', 'while', 'which', 'that', 'as', 'for', 'with', 'where', 'when', 'to'): score -= 0.08
        if best is None or score < best: best, bi = score, i
    return split(cur[:bi]) + split(cur[bi:])


def units(words):
    sents, cur = [], []
    for w in words:
        if cur and (w[0] - cur[-1][1] > 0.8):
            sents.append(cur); cur = []
        cur.append(w)
        t = w[2].strip()
        if re.search(r'[.?!]["\x27]?$', t):
            sents.append(cur); cur = []
    if cur: sents.append(cur)
    out = []
    for c in sents:
        for p in split(c):
            out.append([p[0][0], p[-1][1], ''.join(x[2] for x in p).strip()])
    res = []
    for i, (a, b, s) in enumerate(out):
        nxt = out[i + 1][0] if i + 1 < len(out) else b + 2
        b2 = min(max(b + 0.4, a + 1.5), nxt - 0.05)
        res.append([int(a * 1000), int(max(b2, b) * 1000), s])
    return res


R = {k: units(v) for k, v in W.items()}
json.dump(R, open(os.path.join(ROOT, 'work', 'movie', 'units.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
with open(os.path.join(ROOT, 'work', 'movie', 'units.txt'), 'w', encoding='utf-8') as f:
    for k, v in R.items():
        f.write('== %s %d\n' % (k, len(v)))
        for i, (a, b, s) in enumerate(v):
            f.write('%s.%d %d-%d %s\n' % (k, i, a, b, s))
print(sum(len(v) for v in R.values()))
