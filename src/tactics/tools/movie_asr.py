# ムービーの声を書き起こす: work/movie/asr.json {名前: [[開始, 終了, 英語], ...]}
#   python -X utf8 tools/movie_asr.py [名前...]
import os, sys, json, glob, subprocess, tempfile
from faster_whisper import WhisperModel
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CORE = os.path.join(ROOT, '..', 'core')
OUT = os.path.join(ROOT, 'work', 'movie', os.environ.get('ASROUT', 'asr.json'))


def movies():
    fs = glob.glob(os.path.join(CORE, 'movie', '*.bik')) + glob.glob(os.path.join(CORE, 'movie', '*.BIK')) \
        + glob.glob(os.path.join(CORE, 'locale', 'missions', 'tutorial2', '*.bik'))
    return sorted(set(fs), key=lambda f: os.path.basename(f).lower())


def main():
    files = movies()
    if len(sys.argv) > 1:
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0].lower() in [a.lower() for a in sys.argv[1:]]]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    res = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    m = WhisperModel('large-v3', device='cuda', compute_type='float16', local_files_only=True)
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0].lower()
        wav = os.path.join(tempfile.gettempdir(), 'fotasr.wav')
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vn', '-ac', '1', '-ar', '16000', wav])
        if r.returncode:
            print(name, 'no audio', flush=True)
            continue
        segs, info = m.transcribe(wav, language='en', vad_filter=True, beam_size=5, condition_on_previous_text=False)
        res[name] = [[round(s.start, 2), round(s.end, 2), s.text.strip()] for s in segs]
        print(name, len(res[name]), flush=True)
        json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
