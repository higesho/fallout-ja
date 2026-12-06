# word-level timestamps for subtitle splitting: work/movie/words.json {name: [[start, end, word], ...]}
#   python -X utf8 tools/movie_words.py
import os, sys, json, subprocess, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from movie_asr import movies, ROOT
from faster_whisper import WhisperModel
OUT = os.path.join(ROOT, 'work', 'movie', 'words.json')
USE = ['end_a', 'end_b', 'end_c', 'end_d', 'intro', 'secondary', 'ss00', 'ss01', 'ss02', 'ss03', 'ss04', 'ss05', 'tut2a', 'tut2b', 'tut2c']


def main():
    m = WhisperModel('large-v3', device='cuda', compute_type='float16', local_files_only=True)
    res = {}
    for f in movies():
        name = os.path.splitext(os.path.basename(f))[0].lower()
        if name not in USE: continue
        wav = os.path.join(tempfile.gettempdir(), 'fotasr.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-vn', '-ac', '1', '-ar', '16000', wav], check=True)
        segs, _ = m.transcribe(wav, language='en', vad_filter=(name != 'intro'), beam_size=5,
                               condition_on_previous_text=False, word_timestamps=True)
        res[name] = [[round(w.start, 2), round(w.end, 2), w.word] for s in segs for w in s.words]
        print(name, len(res[name]), flush=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
