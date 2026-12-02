# DLL に入れるデータ build/data.bin を作る
#   text/ja.json（[{file, key, ja}]）→ 'text'、build/chars.bin → 'chars'、build/fontpng/*.png → 'png:...'
import os, json, struct, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def text_blob(entries):
    files = {}
    for e in entries:
        if e['key'].lower() == 'sentinel':
            continue
        files.setdefault(e['file'], []).append((e['key'], e['ja']))
    b = bytearray(b'FTJT' + struct.pack('<I', len(files)))
    for fn in sorted(files):
        p = fn.encode('ascii')
        b += struct.pack('<H', len(p)) + p + struct.pack('<I', len(files[fn]))
        for k, v in files[fn]:
            kb = k.encode('ascii')
            vb = v.encode('utf-16-le')
            b += struct.pack('<H', len(kb)) + kb + struct.pack('<I', len(vb) // 2) + vb
    return bytes(b)


def main():
    entries = json.load(open(os.path.join(ROOT, 'text', 'ja.json'), encoding='utf-8'))
    secs = [('text', text_blob(entries)),
            ('chars', open(os.path.join(ROOT, 'build', 'chars.bin'), 'rb').read())]
    for f in sorted(glob.glob(os.path.join(ROOT, 'build', 'fontpng', '*.png'))):
        secs.append(('png:' + os.path.basename(f), open(f, 'rb').read()))
    # 丸ごと差し替えるファイル: text/files/<core からの相対パス>（UTF-8 で書く）
    fdir = os.path.join(ROOT, 'text', 'files')
    for f in sorted(glob.glob(os.path.join(fdir, '**', '*.*'), recursive=True)):
        rel = os.path.relpath(f, fdir).replace(os.sep, '/').lower()
        secs.append(('file:' + rel, open(f, 'rb').read()))
    # ヘルプ画面（表ではない生のテキスト）: UTF-8 で書いた訳を UTF-16LE（BOM 付き、CRLF）にして差し替える
    hp = os.path.join(ROOT, 'text', 'help_ja.txt')
    if os.path.exists(hp):
        t = open(hp, encoding='utf-8').read().replace('\r\n', '\n').replace('\n', '\r\n')
        secs.append(('file:locale/gui/help.txt', b'\xff\xfe' + t.encode('utf-16-le')))
    head = 8 + 64 * len(secs)
    out = bytearray(b'FTJP' + struct.pack('<I', len(secs)))
    off = head
    for name, data in secs:
        out += name.encode('ascii').ljust(56, b'\0') + struct.pack('<II', off, len(data))
        off += (len(data) + 3) & ~3
    for name, data in secs:
        out += data + b'\0' * (((len(data) + 3) & ~3) - len(data))
    open(os.path.join(ROOT, 'build', 'data.bin'), 'wb').write(out)
    print('data.bin', len(out), 'entries', len(entries), 'sections', len(secs))


if __name__ == '__main__':
    main()
