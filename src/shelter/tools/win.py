# 試験用の操作（前面の窓ではなく、タイトル FSJP_TEST の窓だけを相手にする）
#   python tools/win.py start [args]   試験版 DLL を入れて FalloutShelter.exe を窓で起動
#   python tools/win.py shot NAME      窓の中身を capture/NAME.png に保存
#   python tools/win.py click X Y [right]
#   python tools/win.py move X Y
#   python tools/win.py key K [K..]    esc enter space tab up down left right f1.. a..z 0..9
#   python tools/win.py type TEXT
#   python tools/win.py startrel       配布版 DLL で起動（窓は起動したプロセスのもの）
#   python tools/win.py stop           ゲームを終わらせ、DLL を外す
import sys, os, time, struct, subprocess, shutil, ctypes, ctypes.wintypes as W
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
GAME = os.path.abspath(os.path.join(ROOT, '..'))
TITLE = 'FSJP_TEST'
u = ctypes.windll.user32; g = ctypes.windll.gdi32
u.SetProcessDPIAware()
VK = {'esc': 0x1b, 'enter': 0x0d, 'space': 0x20, 'tab': 0x09, 'back': 0x08, 'up': 0x26, 'down': 0x28,
      'left': 0x25, 'right': 0x27, 'pgup': 0x21, 'pgdn': 0x22, 'home': 0x24, 'end': 0x23, 'del': 0x2e,
      'shift': 0x10, 'ctrl': 0x11}
for i in range(12): VK['f%d' % (i + 1)] = 0x70 + i

HFILE = os.path.join(ROOT, 'capture', 'hwnd.txt')   # 配布版 DLL の試験: 起動した FalloutShelter.exe のプロセスの窓

def pid_window(pid):
    found = []
    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, lp):
        p = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h) and not u.GetParent(h): found.append(h)
        return True
    u.EnumWindows(cb, 0)
    return found[0] if found else 0

def hwnd():
    h = u.FindWindowW(None, TITLE)
    if not h and os.path.exists(HFILE):
        h = int(open(HFILE).read())
        if not u.IsWindow(h): h = 0
    if not h: raise SystemExit('窓 %s が見つからない' % TITLE)
    return h

def shot(name):
    from PIL import Image
    h = hwnd()
    if u.IsIconic(h):   # 最小化されていたら、前面にせずに元の大きさに戻す
        u.ShowWindow(h, 4); time.sleep(1.5)
    r = W.RECT(); u.GetClientRect(h, ctypes.byref(r))
    w, hh = r.right, r.bottom
    hdc = u.GetDC(h); mdc = g.CreateCompatibleDC(hdc); bmp = g.CreateCompatibleBitmap(hdc, w, hh)
    g.SelectObject(mdc, bmp)
    u.PrintWindow(h, mdc, 3)
    buf = ctypes.create_string_buffer(w * hh * 4)
    bi = struct.pack('<IiiHHIIiiII', 40, w, -hh, 1, 32, 0, 0, 0, 0, 0, 0)
    g.GetDIBits(mdc, bmp, 0, hh, buf, ctypes.create_string_buffer(bi, len(bi)), 0)
    g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(h, hdc)
    im = Image.frombuffer('RGB', (w, hh), buf, 'raw', 'BGRX', 0, 1)
    os.makedirs(os.path.join(ROOT, 'capture'), exist_ok=True)
    out = os.path.join(ROOT, 'capture', name + '.png')
    im.save(out); print(out, im.size)

def post(msg, wp, lp):
    u.PostMessageW(hwnd(), msg, wp, lp)

def mouse(x, y, btn=None):
    lp = (y << 16) | (x & 0xffff)
    post(0x200, 0, lp); time.sleep(0.05)
    if btn:
        d, up, mk = (0x201, 0x202, 1) if btn == 'left' else (0x204, 0x205, 2)
        post(d, mk, lp); time.sleep(0.08); post(up, 0, lp); time.sleep(0.15)

def key(k):
    if k in VK: vk = VK[k]
    else: vk = ord(k.upper())
    sc = u.MapVirtualKeyW(vk, 0)
    post(0x100, vk, 1 | (sc << 16)); time.sleep(0.05)
    if len(k) == 1: post(0x102, ord(k), 1 | (sc << 16))
    elif k in ('enter', 'esc', 'space', 'back', 'tab'): post(0x102, {'enter': 13, 'esc': 27, 'space': 32, 'back': 8, 'tab': 9}[k], 1 | (sc << 16))
    time.sleep(0.05); post(0x101, vk, 1 | (sc << 16) | 0xc0000000); time.sleep(0.15)

ARGS = ['-screen-fullscreen', '0', '-screen-width', '1280', '-screen-height', '720']
# Steam から起動しないとゲームが Steam に起動し直させて終わり、Steam 経由で引数を付けると確認が出る。
# 試験のあいだだけ steam_appid.txt を置いて直接起動する（stop で消す）
STEAM = r'C:\Program Files (x86)\Steam\steam.exe'

def launch(extra=()):
    open(os.path.join(GAME, 'steam_appid.txt'), 'w').write('588430')
    subprocess.Popen([os.path.join(GAME, 'FalloutShelter.exe')] + ARGS + list(extra), cwd=GAME, stdout=open(os.path.join(ROOT, 'capture', 'player.log'), 'w'), stderr=subprocess.STDOUT)

def game_pid():
    r = subprocess.run('tasklist /fi "imagename eq FalloutShelter.exe" /fo csv /nh', shell=True, capture_output=True, text=True)
    for l in r.stdout.splitlines():
        if 'FalloutShelter' in l: return int(l.split(',')[1].strip('"'))
    return 0

def start_rel(exe='FalloutShelter.exe'):
    shutil.copy(os.path.join(ROOT, 'build', 'version.dll'), os.path.join(GAME, 'version.dll'))
    launch()
    for i in range(90):
        time.sleep(1)
        pid = game_pid()
        h = pid_window(pid) if pid else 0
        if h: open(HFILE, 'w').write(str(h)); print('started', pid); return
    print('窓が出ない')

def start():
    if os.path.exists(HFILE): os.remove(HFILE)
    shutil.copy(os.path.join(ROOT, 'build', 'test', 'version.dll'), os.path.join(GAME, 'version.dll'))
    env = dict(os.environ)
    launch(sys.argv[2:])
    for i in range(90):
        time.sleep(1)
        if u.FindWindowW(None, TITLE): print('started'); return
    print('窓が出ない')

def stop():
    for i in range(30):
        subprocess.run('taskkill /f /im FalloutShelter.exe', shell=True, capture_output=True)
        time.sleep(1)
        if not game_pid(): break
    if os.path.exists(HFILE): os.remove(HFILE)
    time.sleep(1)
    for f in ('version.dll', 'steam_appid.txt'):
        try: os.remove(os.path.join(GAME, f))
        except OSError as e: print(e)

def cmd(lines, wait=20):
    # ゲームの中の試験用の命令（src/managed/Test.cs）
    out = os.path.join(GAME, 'fsjp_out.txt')
    if os.path.exists(out): os.remove(out)
    open(os.path.join(GAME, 'fsjp_cmd.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    for i in range(wait * 10):
        time.sleep(0.1)
        if os.path.exists(out):
            t = open(out, encoding='utf-8-sig').read()
            if '#done' in t:
                sys.stdout.buffer.write(t.encode('utf-8')); return
    print('応答なし')

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'start': start()
    elif c == 'startrel': start_rel()
    elif c == 'stop': stop()
    elif c == 'shot': shot(sys.argv[2])
    elif c == 'click': mouse(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else 'left')
    elif c == 'move': mouse(int(sys.argv[2]), int(sys.argv[3]))
    elif c == 'key':
        for k in sys.argv[2:]: key(k)
    elif c == 'type':
        for ch in sys.argv[2]: post(0x102, ord(ch), 1); time.sleep(0.05)
    elif c == 'wait': time.sleep(float(sys.argv[2]))
    elif c == 'cmd': cmd([' '.join(sys.argv[2:])])
    elif c == 'dump': cmd(['dump'])
    elif c == 'tap': cmd(['tap %s %s' % (sys.argv[2], sys.argv[3])])
    elif c == 'tapt': cmd(['tapt ' + ' '.join(sys.argv[2:])])
