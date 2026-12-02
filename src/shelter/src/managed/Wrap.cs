// NGUI の折り返し（NGUIText.WrapText）を差し替える。
// 元の処理は、日本語の字が一度出るとそれ以降は空白で切らず、どの字の間でも切るので、
// 「Steam」「Vault」のような英単語が途中で割れる。ここでは
//   - 空白のところ
//   - 日本語の字の前後（行頭に来てはいけない字・行末に来てはいけない字は避ける）
// でだけ切る。元の関数の機械語の先頭に、こちらへ飛ぶ命令を書き込む。
using System;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text;
using UnityEngine;

namespace FSJP
{
    public static class Wrap
    {
        [DllImport("kernel32.dll")]
        static extern bool VirtualProtect(IntPtr addr, UIntPtr size, uint prot, out uint old);
        [DllImport("kernel32.dll")]
        static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll")]
        static extern bool FlushInstructionCache(IntPtr proc, IntPtr addr, UIntPtr size);

        public static void Install()
        {
            try
            {
                var orig = typeof(NGUIText).GetMethod("WrapText", BindingFlags.Static | BindingFlags.Public, null,
                    new[] { typeof(string), typeof(string).MakeByRefType(), typeof(bool) }, null);
                var mine = typeof(Wrap).GetMethod("WrapText", BindingFlags.Static | BindingFlags.Public);
                if (orig == null || mine == null) { Loader.Log("wrap: method not found"); return; }
                RuntimeHelpers.PrepareMethod(orig.MethodHandle);
                RuntimeHelpers.PrepareMethod(mine.MethodHandle);
                IntPtr p = orig.MethodHandle.GetFunctionPointer();
#if FSJP_TEST
                var sb = new StringBuilder();
                for (int k = 0; k < 16; k++) sb.Append(Marshal.ReadByte(p, k).ToString("X2") + " ");
                Loader.Log("wrap: code " + sb);
#endif
                IntPtr q = mine.MethodHandle.GetFunctionPointer();
                if (p == IntPtr.Zero || q == IntPtr.Zero) { Loader.Log("wrap: no code"); return; }
                uint old;
                if (!VirtualProtect(p, (UIntPtr)12, 0x40, out old)) { Loader.Log("wrap: protect failed"); return; }
                // mov rax, q ; jmp rax
                var code = new byte[12];
                code[0] = 0x48; code[1] = 0xB8;
                BitConverter.GetBytes(q.ToInt64()).CopyTo(code, 2);
                code[10] = 0xFF; code[11] = 0xE0;
                Marshal.Copy(code, 0, p, 12);
                VirtualProtect(p, (UIntPtr)12, old, out old);
                FlushInstructionCache(GetCurrentProcess(), p, (UIntPtr)12);
                Loader.Log("wrap: installed " + p.ToString("X") + " -> " + q.ToString("X"));
            }
            catch (Exception e) { Loader.Log("wrap: " + e); }
        }

        static bool IsSpace(int ch) { return ch == 32 || ch == 8202 || ch == 8203; }
        static bool IsJa(int ch) { return ch >= 0x2E80 && ch < 0xFFF0; }
        static bool IsKata(int ch) { return ch >= 0x30A0 && ch <= 0x30FF; }
        // 行頭に置かない字
        const string NoStart = "、。，．・：；？！ー～…‥」』）】〉》〕］｝〟’”ゝゞヽヾぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ々)]}.,!?:;%♪";
        // 行末に置かない字
        const string NoEnd = "「『（【〈《〔［｛〝‘“([{";

        static bool BreakBefore(string text, int i)
        {
            if (i <= 0) return false;
            char c = text[i], a = text[i - 1];
            if (!IsJa(c) && !IsJa(a)) return false;
            if (IsSpace(a) || a == '\n' || IsSpace(c)) return false;
            if (NoStart.IndexOf(c) >= 0 || NoEnd.IndexOf(a) >= 0) return false;
            if (IsKata(a) && IsKata(c)) return false;   // カタカナ語の途中では切らない
            return true;
        }

        static void EndLine(StringBuilder s)
        {
            int n = s.Length - 1;
            if (n > 0 && IsSpace(s[n])) s[n] = '\n';
            else s.Append('\n');
        }

        static void ReplaceSpaceWithNewline(StringBuilder s)
        {
            int n = s.Length - 1;
            if (n > 0 && IsSpace(s[n])) s[n] = '\n';
            else if (n >= 0 && s[n] != '\n') s.Append('\n');   // 空白のない切れ目（日本語の前）では改行を足す
        }

        // 元の NGUIText.WrapText(string, out string, bool) と同じ形
        public static int calls;
        public static bool WrapText(string text, out string finalText, bool keepCharCount)
        {
#if FSJP_TEST
            if (calls++ < 5) Loader.Log("wrap call " + NGUIText.rectWidth + " " + (text ?? "").Replace('\n', '/'));
#endif
            if (NGUIText.rectWidth < 1 || NGUIText.rectHeight < 1 || NGUIText.finalLineHeight < 1f)
            {
                finalText = "";
                return false;
            }
            float h = NGUIText.maxLines > 0 ? Mathf.Min(NGUIText.rectHeight, NGUIText.finalLineHeight * NGUIText.maxLines) : NGUIText.rectHeight;
            int maxLines = NGUIText.maxLines > 0 ? NGUIText.maxLines : 1000000;
            maxLines = Mathf.FloorToInt(Mathf.Min(maxLines, h / NGUIText.finalLineHeight) + 0.01f);
            if (maxLines == 0)
            {
                finalText = "";
                return false;
            }
            if (string.IsNullOrEmpty(text)) text = " ";
            NGUIText.Prepare(text);
            var s = new StringBuilder();
            int length = text.Length;
            float remaining = NGUIText.rectWidth;
            int start = 0;          // まだ s に入れていない部分の先頭
            int i = 0;
            int line = 1;
            int prev = 0;
            bool lineIsEmpty = true; // この行に、切れる場所より前の部分がまだ入っていない
            bool fits = true;
            for (; i < length; i++)
            {
                char c = text[i];
                if (c == '\n')
                {
                    if (line == maxLines) break;
                    remaining = NGUIText.rectWidth;
                    if (start < i) s.Append(text.Substring(start, i - start + 1));
                    else s.Append(c);
                    lineIsEmpty = true;
                    line++;
                    start = i + 1;
                    prev = 0;
                    continue;
                }
                if (NGUIText.encoding && NGUIText.ParseSymbol(text, ref i))
                {
                    i--;
                    continue;
                }
                // 日本語の字の前で切れる: ここまでを確定する
                if (start < i && BreakBefore(text, i))
                {
                    s.Append(text.Substring(start, i - start));
                    lineIsEmpty = false;
                    start = i;
                }
                BMSymbol sym = NGUIText.useSymbols ? NGUIText.GetSymbol(text, i, length) : null;
                float w;
                if (sym == null)
                {
                    float gw = NGUIText.GetGlyphWidth(c, prev);
                    if (gw == 0f) continue;
                    w = NGUIText.finalSpacingX + gw;
                }
                else w = NGUIText.finalSpacingX + sym.advance * NGUIText.fontScale;
                remaining -= w;
                if (IsSpace(c) && start < i)
                {
                    int n = i - start + 1;
                    if (line == maxLines && remaining <= 0f && i < length)
                    {
                        char c2 = text[i];
                        if (c2 < ' ' || IsSpace(c2)) n--;
                    }
                    s.Append(text.Substring(start, n));
                    lineIsEmpty = false;
                    start = i + 1;
                    prev = c;
                }
                if (Mathf.Abs(remaining) > 1e-6f && remaining < 0f)
                {
                    if (!lineIsEmpty && line != maxLines)
                    {
                        // 最後に切れた場所まで戻って改行
                        lineIsEmpty = true;
                        remaining = NGUIText.rectWidth;
                        i = start - 1;
                        prev = 0;
                        if (line++ == maxLines) break;
                        if (keepCharCount) ReplaceSpaceWithNewline(s);
                        else EndLine(s);
                        continue;
                    }
                    // 切れる場所がない: この字の前で無理に切る
                    s.Append(text.Substring(start, Mathf.Max(0, i - start)));
                    bool space = IsSpace(c);
                    // 英単語・カタカナ語の途中で切ったときは「収まらない」と返す（縮める設定のラベルは字を小さくする）
                    if (!space && (!IsJa(c) || (IsKata(c) && i > 0 && IsKata(text[i - 1])))) fits = false;
                    if (line++ == maxLines)
                    {
                        start = i;
                        break;
                    }
                    if (keepCharCount) ReplaceSpaceWithNewline(s);
                    else EndLine(s);
                    lineIsEmpty = true;
                    if (space)
                    {
                        start = i + 1;
                        remaining = NGUIText.rectWidth;
                    }
                    else
                    {
                        start = i;
                        remaining = NGUIText.rectWidth - w;
                    }
                    prev = 0;
                }
                else prev = c;
                if (sym != null)
                {
                    i += sym.length - 1;
                    prev = 0;
                }
            }
            if (start < i) s.Append(text.Substring(start, i - start));
            finalText = s.ToString();
            if (fits)
            {
                if (i != length) return line <= Mathf.Min(NGUIText.maxLines, maxLines);
                return true;
            }
            return false;
        }
    }
}
