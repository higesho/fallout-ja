# DLL をビルドする: python tools/b.py [test]
import subprocess, sys, os
bat = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'build.bat')
r = subprocess.run('"%s" %s' % (os.path.abspath(bat), ' '.join(sys.argv[1:])), shell=True, capture_output=True)
out = r.stdout.decode('cp932', 'replace')
msg = '\n'.join(l for l in out.splitlines() if 'error' in l or 'warning C' in l)
if r.returncode and not msg:
    msg = out[-2000:] + r.stderr.decode('cp932', 'replace')[-2000:]
print(msg or 'ok', r.returncode)
sys.exit(r.returncode)
