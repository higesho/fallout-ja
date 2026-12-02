# Fallout Shelter 日本語化 version.dll のソース

Steam 版 Fallout Shelter の文章を日本語にする `version.dll` と、その組み立てに使う道具です。

- `src/` … version.dll 本体。C の部分（`fsjp.c`・`proxy.c`）と、ゲームの中で動く C# の部分（`managed/`）からなります。Visual Studio 2022 の x64 ツールで `src\build.bat` を実行すると `build\version.dll` ができます。`src\build.bat test` は試験用の版（`build\test\version.dll`、配布しません）を作ります。
  - C# の部分はゲームの `FalloutShelter_Data\Managed` の DLL を参照して組み立て、訳の表 `build\ja.txt.gz` を中に入れます。
  - フックには MinHook（https://github.com/TsudaKageyu/minhook 、BSD 2-Clause）を使います。`src\minhook\` に置いてください（このリポジトリには入っていません）。
- `tools/` … Python の道具。`chunk.py` で原作の文章を訳のファイルに分け、`check_chunk.py` で訳を確かめ、`merge.py` で訳の表 `build\ja.txt.gz` を作ります。`b.py` は組み立てに、`win.py` は試験用の起動・操作に使います。

道具はゲームのフォルダの中の作業フォルダ（例: `Fallout Shelter\_jp\tools`）に置いて使う前提です。

必要なもの: Python 3（Pillow）、訳の表（このリポジトリには入っていません）。
原作のファイルは各自で用意してください。
