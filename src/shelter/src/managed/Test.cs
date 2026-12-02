// 試験用（FSJP_TEST のときだけ入る）: ゲームのフォルダの fsjp_cmd.txt の命令を実行し、結果を fsjp_out.txt に書く
//   tap X Y      画面の座標（左上が 0,0）で NGUI のボタンを押す
//   tapt TEXT    TEXT を含む表示中のラベルの位置を押す
//   dump         表示中のラベルの文字と位置を書き出す
#if FSJP_TEST
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEngine;

namespace FSJP
{
    public static class Test
    {
        const string CMD = "fsjp_cmd.txt", OUT = "fsjp_out.txt";
        static Type tCam, tLabel;
        static BindingFlags SF = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

        public static void Tick()
        {
            Fake.Tick();
            if (!File.Exists(CMD)) return;
            string[] lines;
            try { lines = File.ReadAllLines(CMD); File.Delete(CMD); } catch { return; }
            var sb = new StringBuilder();
            foreach (var line in lines)
            {
                try { Run(line.Trim(), sb); } catch (Exception e) { sb.AppendLine("ERR " + line + ": " + e); }
            }
            sb.AppendLine("#done");
            File.WriteAllText(OUT, sb.ToString(), Encoding.UTF8);
        }

        static void Init()
        {
            if (tCam != null) return;
            var asm = AppDomain.CurrentDomain.GetAssemblies().First(a => a.GetName().Name == "Assembly-CSharp");
            tCam = asm.GetType("UICamera");
            tLabel = asm.GetType("UILabel");
        }

        static Vector3 ScreenPos(Component c)
        {
            var cam = FindCam(c.gameObject.layer);
            var p = cam ? cam.WorldToScreenPoint(c.transform.position) : Vector3.zero;
            return new Vector3(p.x, Screen.height - p.y, 0);
        }

        static Camera FindCam(int layer)
        {
            var m = tCam.GetMethod("FindCameraForLayer", SF);
            var uc = m != null ? m.Invoke(null, new object[] { layer }) as Component : null;
            return uc ? uc.GetComponent<Camera>() : Camera.main;
        }

        static void Run(string line, StringBuilder sb)
        {
            Init();
            if (line.Length == 0) return;
            var a = line.Split(new[] { ' ' }, 2);
            switch (a[0])
            {
                case "dump":
                    sb.AppendLine("screen " + Screen.width + "x" + Screen.height);
                    foreach (var o in UnityEngine.Object.FindObjectsByType(tLabel, FindObjectsSortMode.None))
                    {
                        var c = (Component)o;
                        if (!c.gameObject.activeInHierarchy) continue;
                        var t = (string)tLabel.GetProperty("text").GetValue(c, null);
                        if (string.IsNullOrEmpty(t)) continue;
                        var p = ScreenPos(c);
                        sb.AppendLine(string.Format("{0},{1}\t{2}\t{3}", (int)p.x, (int)p.y, c.name, t.Replace("\n", "\\n")));
                    }
                    break;
                case "mtap":   // ゲームの画面（部屋など）を押す: FingerGestures の入力を差し替える
                case "mdrag":  // mdrag X1 Y1 X2 Y2: 押したまま動かす
                case "mlong":  // 長押し
                    {
                        var v = a[1].Split(' ').Select(float.Parse).ToArray();
                        Fake.Start(a[0], v);
                        sb.AppendLine(a[0] + " queued");
                        break;
                    }
                case "eng":   // 英語の文が残っているラベル（隠れているものも）
                    foreach (var l in Resources.FindObjectsOfTypeAll<UILabel>())
                    {
                        var t = l.text;
                        if (string.IsNullOrEmpty(t) || !System.Text.RegularExpressions.Regex.IsMatch(t, "[A-Za-z]{2,} [a-z]{2,}")) continue;
                        if (System.Text.RegularExpressions.Regex.IsMatch(t, "[぀-鿿]")) continue;
                        sb.AppendLine((l.gameObject.activeInHierarchy ? "A " : "- ") + Path(l.transform) + "\t" + t.Replace("\n", "\\n"));
                    }
                    break;
                case "tap":
                    {
                        var xy = a[1].Split(' ');
                        Tap(new Vector3(float.Parse(xy[0]), Screen.height - float.Parse(xy[1]), 0), sb);
                        break;
                    }
                case "tapt":
                    foreach (var o in UnityEngine.Object.FindObjectsByType(tLabel, FindObjectsSortMode.None))
                    {
                        var c = (Component)o;
                        if (!c.gameObject.activeInHierarchy) continue;
                        var t = (string)tLabel.GetProperty("text").GetValue(c, null);
                        if (t == null || !t.Contains(a[1])) continue;
                        var p = ScreenPos(c);
                        sb.AppendLine("label " + c.name + " at " + p);
                        Tap(new Vector3(p.x, Screen.height - p.y, 0), sb);
                        return;
                    }
                    sb.AppendLine("no label " + a[1]);
                    break;
                case "fonts":
                    {
                        var IF = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                        foreach (var l in UnityEngine.Object.FindObjectsByType<UILabel>(FindObjectsSortMode.None))
                        {
                            if (!l.gameObject.activeInHierarchy) continue;
                            Func<string, string> fv = n => { var f = typeof(UILabel).GetField(n, IF); var v = f == null ? null : f.GetValue(l) as UnityEngine.Object; return v ? v.name : "-"; };
                            sb.AppendLine(l.name + " | " + l.text.Replace("\n", "\\n") + " | ttf=" + fv("mTrueTypeFont") + " font=" + fv("mFont") + " active=" + fv("mActiveTTF") + " mat=" + (l.material ? l.material.name : "-") + " typo=" + typeof(UILabel).GetField("mFontTypografy", IF).GetValue(l) + " size=" + l.fontSize + " spY=" + l.spacingY + " w=" + l.width + " h=" + l.height + " ovf=" + l.overflowMethod);
                        }
                        break;
                    }
                case "export":
                    // 今の表（Google のシートから読み込んだあと）の英語を書き出す: 名前<TAB>英語（改行は \n）
                    {
                        var o = new StringBuilder();
                        foreach (var src in I2.Loc.LocalizationManager.Sources)
                            foreach (var t in src.mTerms)
                                if (t != null && t.Term != null && t.Languages != null && t.Languages.Length > 0)
                                    o.Append(t.Term).Append('\t').Append(Loader.Original(t.Term, t.Languages[0]).Replace("\r", "").Replace("\n", "\\n")).Append('\n');
                        File.WriteAllText(a.Length > 1 ? a[1] : "fsjp_terms.txt", o.ToString(), new UTF8Encoding(false));
                        sb.AppendLine("exported");
                        break;
                    }
                case "tr":
                    sb.AppendLine("lang " + I2.Loc.LocalizationManager.CurrentLanguage + " sources " + I2.Loc.LocalizationManager.Sources.Count);
                    sb.AppendLine("translation " + I2.Loc.LocalizationManager.GetTermTranslation(a[1]));
                    foreach (var src in I2.Loc.LocalizationManager.Sources)
                    {
                        var td = src.GetTermData(a[1]);
                        sb.AppendLine("source " + src.name + " id " + src.GetInstanceID() + " terms " + src.mTerms.Count + " -> " + (td == null ? "none" : string.Join(" | ", td.Languages)));
                    }
                    break;
                default:
                    sb.AppendLine("unknown " + line);
                    break;
            }
        }

        // NGUI の UICamera.Raycast で当たった物に OnPress / OnClick を送る（pos は Unity の画面座標: 左下が 0,0）
        static void Tap(Vector3 pos, StringBuilder sb)
        {
            GameObject hit = null;
            foreach (var m in tCam.GetMethods(SF).Where(m => m.Name == "Raycast"))
            {
                var ps = m.GetParameters();
                if (ps.Length == 1) { m.Invoke(null, new object[] { pos }); }
                else if (ps.Length == 2) { var args = new object[] { pos, null }; m.Invoke(null, args); }
                else continue;
                var f = tCam.GetField("hoveredObject", SF);
                var pr = tCam.GetProperty("hoveredObject", SF);
                hit = (f != null ? f.GetValue(null) : pr != null ? pr.GetValue(null, null) : null) as GameObject;
                if (hit) break;
            }
            if (!hit) { sb.AppendLine("tap: nothing at " + pos); return; }
            sb.AppendLine("tap: " + Path(hit.transform));
            var notify = tCam.GetMethod("Notify", SF);
            notify.Invoke(null, new object[] { hit, "OnPress", true });
            notify.Invoke(null, new object[] { hit, "OnPress", false });
            notify.Invoke(null, new object[] { hit, "OnClick", null });
        }

        static string Path(Transform t)
        {
            var s = t.name;
            while (t.parent) { t = t.parent; s = t.name + "/" + s; }
            return s;
        }
    }
    // FingerGestures の入力（マウス）を、試験の命令で動かす。動いていないときは本物のマウスのまま
    class Fake : IFGInputOverrider
    {
        static readonly Fake inst = new Fake();
        static float[] v;
        static string kind;
        static int f = -1;
        Vector3 pos; bool down;
        public Vector3 Position { get { return pos; } }
        public bool IsHoldingTwistAndPinch { get { return false; } }
        public bool IsStartingPivot { get { return false; } }
        public bool IsHoldingPivot { get { return false; } }
        public bool IsHoldingTwist { get { return false; } }
        public bool GetMouseButton(int i) { return i == 0 && down; }

        public static void Start(string k, float[] args) { kind = k; v = args; f = 0; FGInputProvider.InputOverrider = inst; }

        static Vector3 P(float x, float y) { return new Vector3(x, Screen.height - y, 0); }

        public static void Tick()
        {
            if (f < 0) return;
            int n = f++;
            if (kind == "mdrag")
            {
                // 5 フレーム止めて押す → 30 フレームで動かす → 10 フレーム止めて離す
                float t = Mathf.Clamp01((n - 5) / 30f);
                inst.pos = P(Mathf.Lerp(v[0], v[2], t), Mathf.Lerp(v[1], v[3], t));
                inst.down = n >= 2 && n < 45;
                if (n > 50) Stop();
            }
            else
            {
                int hold = kind == "mlong" ? 90 : 3;
                inst.pos = P(v[0], v[1]);
                inst.down = n >= 3 && n < 3 + hold;
                if (n > 3 + hold + 5) Stop();
            }
        }

        static void Stop() { inst.down = false; f = -1; FGInputProvider.InputOverrider = null; }
    }
}
#endif
