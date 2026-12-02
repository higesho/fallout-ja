// Fallout Shelter 日本語化: ゲームの文章の表（I2 Localization）を日本語に差し替え、日本語の字のフォントを足す
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using UnityEngine;
using UnityEngine.LowLevel;
using I2.Loc;

namespace FSJP
{
    public static class Loader
    {
        static Dictionary<string, string> ja;
        // 書き換えた表と、そのときの目印（表が読み込み直されると別の TermData になる）
        static readonly Dictionary<LanguageSource, TermData> marks = new Dictionary<LanguageSource, TermData>();
        static readonly HashSet<LanguageSource> hooked = new HashSet<LanguageSource>();
        static int frame;
        static readonly System.Reflection.MethodInfo LocalizeAll = typeof(LocalizationManager).GetMethod("LocalizeAll",
            System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);

        public static void Log(string s)
        {
#if FSJP_TEST
            try { File.AppendAllText("fsjp_cs.txt", "[" + frame + "] " + s + "\n"); } catch { }
#endif
        }

        public static void Init()
        {
            ja = LoadTable("ja.txt.gz");
            Log("table " + ja.Count);
            foreach (var src in Resources.FindObjectsOfTypeAll<LanguageSource>()) Patch(src, "init");
            Fonts.Init();
            Wrap.Install();
            // 毎フレームの Update の段に自分の処理を足す
            var loop = PlayerLoop.GetCurrentPlayerLoop();
            var top = loop.subSystemList;
            for (int i = 0; i < top.Length; i++)
            {
                if (top[i].type != typeof(UnityEngine.PlayerLoop.Update)) continue;
                var subs = new List<PlayerLoopSystem>(top[i].subSystemList ?? new PlayerLoopSystem[0]);
                subs.Insert(0, new PlayerLoopSystem { type = typeof(Loader), updateDelegate = Tick });
                top[i].subSystemList = subs.ToArray();
            }
            loop.subSystemList = top;
            PlayerLoop.SetPlayerLoop(loop);
        }

        // 表が今の形のまま書き換え済みか（読み込み直されたら false）
        static bool IsPatched(LanguageSource src)
        {
            TermData m;
            return marks.TryGetValue(src, out m) && m != null && src.mTerms.Count > 0 && src.mTerms.Contains(m) && ja.ContainsKey(m.Term) && m.Languages[0] == ja[m.Term];
        }

        static void Patch(LanguageSource src, string why)
        {
            if (src == null) return;
            if (!hooked.Contains(src))
            {
                hooked.Add(src);
                // Google のシートから読み込み直したあと（ゲームが表示を更新する前）に書き換える
                src.Event_OnSourceUpdateFromGoogle += s => Patch(s, "google");
            }
            if (IsPatched(src)) return;
            int n = 0;
            TermData mark = null;
            foreach (var t in src.mTerms)
            {
                string v;
                if (t == null || t.Term == null || !ja.TryGetValue(t.Term, out v)) continue;
#if FSJP_TEST
                if (t.Languages.Length > 0 && t.Languages[0] != v) orig[t.Term] = t.Languages[0];
#endif
                if (t.Languages.Length > 0 && !string.IsNullOrEmpty(t.Languages[0]) && t.Languages[0] != v && !enMap.ContainsKey(t.Languages[0]))
                    enMap[t.Languages[0]] = v;
                for (int i = 0; i < t.Languages.Length; i++) t.Languages[i] = v;
                if (t.Languages_Touch != null)
                    for (int i = 0; i < t.Languages_Touch.Length; i++)
                        if (!string.IsNullOrEmpty(t.Languages_Touch[i])) t.Languages_Touch[i] = v;
                if (mark == null) mark = t;
                n++;
            }
            marks[src] = mark;
            Log("patch(" + why + ") " + src.name + " #" + src.GetInstanceID() + " terms " + src.mTerms.Count + " replaced " + n);
        }

#if FSJP_TEST
        // 書き換える前の英語（試験用の書き出しに使う）
        static readonly Dictionary<string, string> orig = new Dictionary<string, string>();
        public static string Original(string term, string cur)
        {
            string s;
            return orig.TryGetValue(term, out s) ? s : cur;
        }
#endif

        // 英語の原文 → 日本語。表を通さずに英語を直接入れるラベルを直す
        static readonly Dictionary<string, string> enMap = new Dictionary<string, string>();

        static void FixLabels()
        {
            foreach (var l in UnityEngine.Object.FindObjectsByType<UILabel>(FindObjectsSortMode.None))
            {
                string t = l.text, v;
                if (!string.IsNullOrEmpty(t) && enMap.TryGetValue(t, out v)) l.text = v;
            }
        }

        static Dictionary<string, string> LoadTable(string name)
        {
            var d = new Dictionary<string, string>();
            var st = typeof(Loader).Assembly.GetManifestResourceStream(name);
            if (st == null) return d;
            using (var gz = new GZipStream(st, CompressionMode.Decompress))
            using (var r = new StreamReader(gz, Encoding.UTF8))
            {
                string line;
                while ((line = r.ReadLine()) != null)
                {
                    int t = line.IndexOf('\t');
                    if (t <= 0) continue;
                    d[line.Substring(0, t)] = line.Substring(t + 1).Replace("\\n", "\n");
                }
            }
            return d;
        }

        static void Tick()
        {
            frame++;
#if FSJP_TEST
            Test.Tick();
#endif
            try
            {
                // LocalizationManager の初期化はゲームに任せる（先に触ると SteamManager が二重に作られ落ちる）。Sources は読むだけ
                var list = LocalizationManager.Sources;
                for (int i = 0; i < list.Count; i++)
                {
                    var src = list[i];
                    if (src != null && !IsPatched(src))
                    {
                        Patch(src, "tick");
                        src.UpdateDictionary();
                        // すでに英語で表示されたラベルを出し直す（I2 が Google のシートを読んだあとにするのと同じ）
                        LocalizeAll.Invoke(null, new object[] { true });
                    }
                }
                if (frame % 30 == 0) { Fonts.PatchTable(); Fonts.PatchUIFonts(); Fonts.PatchLabels(); }
                if (frame % 10 == 5) FixLabels();
            }
            catch (Exception e) { Log(e.ToString()); }
        }
    }
}
