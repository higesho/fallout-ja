// 日本語の字: ゲームのフォント（英字だけ）の代わりに日本語のフォントを使わせる。
// UILabel は始まるときに FontManager の表（言語ごと・字体の種類ごと）からフォントを選ぶので、その表の中身を差し替える。
// すでに始まっているラベルは、フォントを直接差し替える。
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace FSJP
{
    public static class Fonts
    {
        static Font jpBold, jpMono;
        static readonly Dictionary<Font, Font> map = new Dictionary<Font, Font>();
        static bool tableDone;
        const BindingFlags IF = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

        [System.Runtime.InteropServices.DllImport("gdi32.dll", CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
        static extern int AddFontResourceExW(string path, uint fl, IntPtr res);

        static bool CanDraw(Font f, string s)
        {
            if (f == null) return false;
            f.RequestCharactersInTexture(s, 32);
            CharacterInfo ci;
            return f.GetCharacterInfo(s[0], out ci, 32) && ci.advance > 0;
        }

        static Font Try(string what, Func<Font> mk)
        {
            Font f = null;
            try { f = mk(); } catch (Exception e) { Loader.Log(what + " ex " + e.Message); }
            bool ok = CanDraw(f, "日本");
            Loader.Log(what + " -> " + (f == null ? "null" : f.name + " dyn=" + f.dynamic + " names=" + string.Join(",", f.fontNames ?? new string[0])) + " draw=" + ok);
            return ok ? f : null;
        }

        // Windows の日本語フォントを使う（フォントは配らない）。Unity は名前の先頭から順に、入っているものを使う
        public static string[] BoldNames = { "BIZ UDPGothic Bold", "BIZ UDPGothic", "Yu Gothic UI Bold", "Yu Gothic Bold", "Meiryo UI", "MS UI Gothic" };
        public static string[] MonoNames = { "BIZ UDGothic Bold", "BIZ UDGothic", "MS Gothic" };

        public static void Init()
        {
            jpBold = Try("bold", () => Font.CreateDynamicFontFromOSFont(BoldNames, 32));
            if (jpBold == null) return;
            jpMono = Try("mono", () => Font.CreateDynamicFontFromOSFont(MonoNames, 32)) ?? jpBold;
            jpBold.hideFlags = jpMono.hideFlags = HideFlags.DontUnloadUnusedAsset;
        }

        static Font Map(Font f)
        {
            if (f == null || f == jpBold || f == jpMono) return null;
            Font r;
            if (map.TryGetValue(f, out r)) return r;
            r = f.name.IndexOf("mono", StringComparison.OrdinalIgnoreCase) >= 0 ? jpMono : jpBold;
            map[f] = r;
            Loader.Log("map font " + f.name + " -> " + r.name);
            return r;
        }

        // FontManager の表を差し替える（一度だけ）
        public static void PatchTable()
        {
            if (tableDone || jpBold == null) return;
            foreach (var o in Resources.FindObjectsOfTypeAll(typeof(FontManager)))
            {
                var lists = typeof(FontManager).GetField("m_fontsLists", IF).GetValue(o) as IList;
                if (lists == null) continue;
                int n = 0;
                foreach (var fl in lists)
                {
                    if (fl == null) continue;
                    foreach (var fname in new[] { "m_fonts", "m_customFonts" })
                    {
                        var arr = fl.GetType().GetField(fname, IF).GetValue(fl) as IList;
                        if (arr == null) continue;
                        for (int i = 0; i < arr.Count; i++)
                        {
                            var m = Map(arr[i] as Font);
                            if (m != null) { arr[i] = m; n++; }
                        }
                    }
                }
                Loader.Log("FontManager patched " + n);
                tableDone = true;
            }
        }

        static readonly HashSet<UIFont> uiDone = new HashSet<UIFont>();
        static readonly HashSet<UILabel> labelsDone = new HashSet<UILabel>();
        static readonly FieldInfo fDyn = typeof(UIFont).GetField("mDynamicFont", IF), fDynSize = typeof(UIFont).GetField("mDynamicFontSize", IF),
            fRepl = typeof(UIFont).GetField("mReplacement", IF), fStyle = typeof(UIFont).GetField("mDynamicFontStyle", IF), fMat = typeof(UIFont).GetField("mMat", IF);

        // NGUI のビットマップ字体（UIFont）に日本語の動的フォントを付けて、動的フォントとして描かせる
        public static void PatchUIFonts()
        {
            if (jpBold == null) return;
            foreach (var u in Resources.FindObjectsOfTypeAll<UIFont>())
            {
                if (u == null || uiDone.Contains(u)) continue;
                uiDone.Add(u);
                if (fRepl.GetValue(u) as UIFont != null) continue;   // ほかの字体の代わりを指すだけのもの
                var cur = fDyn.GetValue(u) as Font;
                int size = cur != null ? (int)fDynSize.GetValue(u) : (u.bmFont != null ? u.bmFont.charSize : 0);
                if (size <= 0) size = 32;
                var jp = cur != null ? Map(cur) : (u.name.IndexOf("mono", StringComparison.OrdinalIgnoreCase) >= 0 ? jpMono : jpBold);
                if (jp == null) continue;
                fDyn.SetValue(u, jp);
                fDynSize.SetValue(u, size);
                fStyle.SetValue(u, FontStyle.Bold);
                fMat.SetValue(u, jp.material);
                u.MarkAsChanged();
                Loader.Log("uifont " + u.name + " size " + size + " -> " + jp.name);
            }
        }

        // 始まっているラベル（と、まだ始まっていない部品の元）のフォントを差し替える
        public static void PatchLabels()
        {
            if (jpBold == null) return;
            int n = 0;
            foreach (var l in Resources.FindObjectsOfTypeAll<UILabel>())
            {
                if (l == null || labelsDone.Contains(l)) continue;
                labelsDone.Add(l);
                var m = Map(l.trueTypeFont);
                if (m != null) { l.trueTypeFont = m; n++; }
                // 英字の字体に合わせて詰めた行間は、日本語の字では上下が重なる
                if (l.spacingY < 0) { l.spacingY = 0; n++; }
                if (n > 0) l.MarkAsChanged();
            }
            if (n > 0) Loader.Log("labels patched " + n);
        }
    }
}
