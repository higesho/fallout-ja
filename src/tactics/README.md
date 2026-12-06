# Fallout Tactics 日本語化 dsound.dll のソース

Steam 版 Fallout Tactics: Brotherhood of Steel の文字表示を日本語にする `dsound.dll` と、その組み立てに使う道具です。

- `src/` … dsound.dll 本体（C）。Visual Studio 2022 の x86 ツールで `src\build.bat` を実行すると `build\dsound.dll` ができます。`src\build.bat test` は試験用の版（`build\test\dsound.dll`、配布しません）を作ります。DLL には `build\data.bin`（訳の表と字の画像）と、ムービーの字幕の表 `build\moviesub_data.h`・字幕の字 `build\subfont.ttf` を入れます。
- `tools/` … Python の道具。`extract.py` で原作の文章を集め、`chunk.py` で訳のファイルに分け、`merge.py` で訳をまとめ、`make_font.py` で字の画像を、`make_data.py` で `build\data.bin` を作ります。`check_chunk.py`・`check_terms.py` は訳のファイルの確かめに、`b.py` は組み立てに、`win.py` は試験用の起動・操作に使います。
- ムービーの字幕: `movie_asr.py`・`movie_words.py`（faster-whisper）でセリフを書き起こし、`movie_units.py` で字幕の単位に分け、訳（`text\movies_ja.txt`）と `movie_build.py` で `text\movies.json` を、`gen_moviesub.py` で `build\moviesub_data.h` と `build\subfont.ttf`（BIZ UDPゴシック Bold から使う字だけ）を作ります。`show_wrap.py` は字幕の改行位置の確かめに使います。字幕は `src\moviesub.c` が Bink の `BinkCopyToBuffer` のあとにフレームへ描きます。

道具はゲームのフォルダの中の作業フォルダ（例: `Fallout Tactics\_jp\tools`）に置いて使う前提です。

必要なもの: Python 3（Pillow、fontTools、faster-whisper）、東雲フォントと美咲フォントの BDF（`font\`）、BIZ UDPゴシック Bold（`work\fonts\`）、訳の表（このリポジトリには入っていません）。
原作のファイル（BOS.exe、core\*.bos など）は各自で用意してください。
