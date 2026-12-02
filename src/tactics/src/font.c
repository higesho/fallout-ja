/* 日本語の字の描画
   ゲームの AntiFont は字を (ch & 0xff) - 0x20 番の絵で引く（0x77fad0）。
   0x100 以上の字は、東雲フォントで作った「日本語だけのフォント」（gui/font/jp/*.png）を
   ゲーム自身のフォント読み込み（0x75e740）で別フォントとして読み、その字の絵を返す。 */
#include "fotjp.h"
#include <intrin.h>

#define PAGE 256

static const WORD *g_cp;     /* 字の一覧（昇順） */
static int g_ncp;

void font_load_chars(const BYTE *p, int size)
{
    g_cp = (const WORD *)p;
    g_ncp = size / 2;
    jlog("font: %d chars", g_ncp);
}

static int cp_index(unsigned ch)
{
    int lo = 0, hi = g_ncp - 1;
    while (lo <= hi) {
        int m = (lo + hi) >> 1;
        if (g_cp[m] == ch) return m;
        if (g_cp[m] < ch) lo = m + 1; else hi = m - 1;
    }
    return -1;
}

/* ゲームの関数 */
typedef void *(__fastcall *gstr_ctor_t)(GStr *, void *, const char *, int);
typedef void *(__fastcall *font_get_t)(void *, void *, GStr *, int, GStr *);
#define gstr_ctor ((gstr_ctor_t)0x6c8bf0)
#define font_get ((font_get_t)0x75e740)

/* 元のフォント（AntiFont）ごとの日本語ページ */
typedef struct { void *base; char stem[40]; void *page[2][64]; } JFont;

/* 高さ 12 ドットより低く切り抜かれる欄に描くときは小さい字（<stem>_s）を使う */
static int g_small;
static int g_fit;      /* 文字列ごと小さい字で描いている */
/* 書式つき文字の組み版（0x71fbe0: 作戦説明・ログ・説明文など）の中にいる。
   その外の短い表示（一覧・数値の欄・タブなど）は行の間隔が 10 ドットほどしかないので、小さい字があるフォントでは小さい字を使う */
static int g_rich;
static JFont g_jf[32];
static int g_njf;

static JFont *jfont_of(void *f)
{
    int i;
    GStr *path = (GStr *)((BYTE *)f + 0x34);
    const wchar_t *w;
    char *d;
    for (i = 0; i < g_njf; i++) if (g_jf[i].base == f) return &g_jf[i];
    if (g_njf >= 32) return NULL;
    memset(&g_jf[g_njf], 0, sizeof(JFont));
    g_jf[g_njf].base = f;
    /* "gui/font/fnt_Monitor.png" → "fnt_monitor" */
    w = path->p;
    if (w) {
        const wchar_t *b = w, *q;
        for (q = w; *q; q++) if (*q == '/' || *q == '\\') b = q + 1;
        d = g_jf[g_njf].stem;
        for (q = b; *q && *q != '.' && d < g_jf[g_njf].stem + 39; q++) {
            wchar_t c = *q;
            if (c >= 'A' && c <= 'Z') c += 32;
            *d++ = (char)c;
        }
        *d = 0;
    }
    jlog("font: base %p stem '%s' +18=%d +1c=%d +2c=%d", f, g_jf[g_njf].stem,
         *(int *)((BYTE *)f + 0x18), *(int *)((BYTE *)f + 0x1c), *(int *)((BYTE *)f + 0x2c));
    return &g_jf[g_njf++];
}

static void *jpage(JFont *j, int page, int sm)
{
    char stem[48], name[96], path[128];
    GStr gn, gp;
    int spacing;
    void **slot;
    if (page >= 64) return NULL;
    slot = &j->page[sm][page];
    if (*slot) return *slot == (void *)1 ? NULL : *slot;
    sprintf(stem, sm ? "%s_s" : "%s", j->stem);
    if (!j->stem[0] || !vfs_has_font(stem)) { *slot = (void *)1; return NULL; }
    sprintf(name, "jp_%s_%d", stem, page);
    sprintf(path, "gui/font/jp/%s_%d.png", stem, page);
    gstr_ctor(&gn, NULL, name, *(int *)0x82ea44);
    gstr_ctor(&gp, NULL, path, *(int *)0x82ea44);
    spacing = *(int *)((BYTE *)j->base + 0x2c);
    *slot = font_get(*(void **)0x8b2a08, NULL, &gn, spacing, &gp);
    jlog("font: load %s -> %p", path, *slot);
    if (!*slot) { *slot = (void *)1; return NULL; }
    return *slot;
}

typedef void *(__fastcall *glyph_t)(void *, void *, unsigned);
static glyph_t o_glyph;

static void *__fastcall h_glyph(void *f, void *edx, unsigned ch)
{
    int idx;
    JFont *j;
    void *jf;
    BYTE *v0, *v1;
    ch &= 0xffff;
#ifdef FOTJP_TEST
    if (ch >= 0x80) {
        static unsigned seen[64]; static int ns;
        int k;
        for (k = 0; k < ns && seen[k] != ch; k++) ;
        if (k == ns && ns < 64) { seen[ns++] = ch; jlog("glyph %04x font %p", ch, f); }
    }
#endif
    if (ch < 0x100) return o_glyph(f, edx, ch);
    idx = cp_index(ch);
    if (idx < 0) return o_glyph(f, edx, '?');
    j = jfont_of(f);
    if (!j) return NULL;
    jf = (g_small || !g_rich) ? jpage(j, idx / PAGE, 1) : NULL;
    if (!jf) jf = jpage(j, idx / PAGE, 0);
    if (!jf) return o_glyph(f, edx, '?');
    v0 = *(BYTE **)((BYTE *)jf + 0xc);
    v1 = *(BYTE **)((BYTE *)jf + 0x10);
    idx %= PAGE;
    if (!v0 || idx >= (v1 - v0) / 4) return NULL;
    return ((void **)v0)[idx];
}

/* フォントを作る関数（0x77f060）の後で、日本語の字が収まるよう行の高さを広げる */
typedef void *(__cdecl *mkfont_t)(GStr *, GStr *, int, void *, void *, int);
static mkfont_t o_mkfont;
static const struct { const char *stem; int h; } g_lh[] = {
    {"fnt_monitor", 13}, {"fnt_lite", 13}, {"fnt_monitor_outline", 14}, {NULL, 0}
};

static void *__cdecl h_mkfont(GStr *name, GStr *path, int sp, void *a, void *b, int c)
{
    void *f = o_mkfont(name, path, sp, a, b, c);
    int i, *h;
    char stem[40], *d = stem;
    const wchar_t *w, *q, *base;
    if (!f || !path || !(w = path->p)) return f;
    base = w;
    for (q = w; *q; q++) if (*q == '/' || *q == '\\') base = q + 1;
    for (q = base; *q && *q != '.' && d < stem + 39; q++) *d++ = (char)((*q >= 'A' && *q <= 'Z') ? *q + 32 : *q);
    *d = 0;
    h = (int *)((BYTE *)f + 0x1c);
    for (i = 0; g_lh[i].stem; i++)
        if (!strcmp(stem, g_lh[i].stem) && *h < g_lh[i].h) { *h = g_lh[i].h; break; }
    return f;
}

/* 字を描く関数（0x77fb50）: 引数の最後が切り抜きの四角（左, 上, 右, 下） */
typedef int (__fastcall *dch_t)(void *, void *, void *, int *, unsigned, int *);
static dch_t o_dch;
static int __fastcall h_dch(void *f, void *edx, void *a1, int *pos, unsigned ch, int *clip)
{
    int r;
#ifdef FOTJP_TEST
    static struct { void *f; int y; } seen[256];
    static int ns;
    if ((ch & 0xffff) >= 0x100 && pos && clip && ns < 256) {
        int k;
        for (k = 0; k < ns && !(seen[k].f == f && seen[k].y == pos[1]); k++) ;
        if (k == ns) {
            seen[ns].f = f; seen[ns].y = pos[1]; ns++;
            jlog("dch font %p ch %04x pos %d,%d clip [%d %d %d %d] ret %p", f, ch & 0xffff, pos[0], pos[1], clip[0], clip[1], clip[2], clip[3], _ReturnAddress());
        }
    }
#endif
    g_small = g_fit || ((ch & 0xffff) >= 0x100 && clip && clip[3] - clip[1] < 12);
    r = o_dch(f, edx, a1, pos, ch, clip);
    g_small = 0;
    return r;
}

/* 文字列の幅（今の字の大きさで） */
static int str_width(void *f, const wchar_t *p, int n)
{
    int i, w = 0, sp = *(int *)((BYTE *)f + 0x2c);
    for (i = 0; i < n; i++) {
        BYTE *g = h_glyph(f, NULL, p[i]);
        if (g) w += *(int *)(g + 8) + sp;
    }
    return w;
}

/* 文字列を描く関数（0x77fbe0）。日本語を含む文字列が 1 行の欄の切り抜きの幅に収まらないときは、
   文字列ごと小さい字で描く。左にはみ出していた（中央・右寄せの）ものは欄の中央に置き直す。 */
typedef int (__fastcall *dstr_t)(void *, void *, void *, int *, GStr *, int *);
static dstr_t o_dstr;
static int __fastcall h_dstr(void *f, void *edx, void *a1, int *pos, GStr *str, int *clip)
{
    const wchar_t *p;
    int n, i, w, w2, np[2], r;
    if (!clip || !pos || !str || !(p = str->p) || (n = ((int *)p)[-1]) <= 0) return o_dstr(f, edx, a1, pos, str, clip);
#ifdef FOTJP_TEST
    {
        static DWORD seen[512];
        static int ns;
        DWORD h = 2166136261u;
        int k;
        char u[256];
        for (k = 0; k < n; k++) h = (h ^ p[k]) * 16777619u;
        h ^= pos[0] * 31 + pos[1];
        for (k = 0; k < ns && seen[k] != h; k++) ;
        if (k == ns && ns < 512) {
            seen[ns++] = h;
            k = WideCharToMultiByte(CP_UTF8, 0, p, n < 60 ? n : 60, u, sizeof u - 1, NULL, NULL);
            u[k] = 0;
            jlog("dstr font %p pos %d,%d clip [%d %d %d %d] n %d ret %p '%s'", f, pos[0], pos[1], clip[0], clip[1], clip[2], clip[3], n, _ReturnAddress(), u);
        }
    }
#endif
    for (i = 0; i < n && p[i] < 0x100; i++) ;
    if (i == n) return o_dstr(f, edx, a1, pos, str, clip);
    /* 1 行の欄（高さ 24 未満）の切り抜きだけを見る。大きい切り抜きは画面の一部の描き直し（変わった所だけ）のこともある */
    if (clip[3] - clip[1] >= 24) return o_dstr(f, edx, a1, pos, str, clip);
    w = str_width(f, p, n);
    if (pos[0] >= clip[0] && pos[0] + w <= clip[2]) return o_dstr(f, edx, a1, pos, str, clip);
    g_small = 1;
    w2 = str_width(f, p, n);
    g_small = 0;
    if (w2 >= w) return o_dstr(f, edx, a1, pos, str, clip);
    np[0] = pos[0];
    np[1] = pos[1];
    if (pos[0] < clip[0]) {
        np[0] = clip[0] + (clip[2] - clip[0] - w2) / 2;
        if (np[0] < clip[0]) np[0] = clip[0];
    }
    g_fit = 1;
    r = o_dstr(f, edx, a1, np, str, clip);
    g_fit = 0;
    return r;
}

typedef int (__fastcall *rich_t)(void *, void *, void *, void *, void *, void *, void *);
static rich_t o_rich;
static int __fastcall h_rich(void *t, void *edx, void *a1, void *a2, void *a3, void *a4, void *a5)
{
    int r;
    g_rich++;
    r = o_rich(t, edx, a1, a2, a3, a4, a5);
    g_rich--;
    return r;
}

void font_init(void)
{
    o_rich = (rich_t)make_tramp(VA(0x71fbe0), 8);
    patch_jmp(VA(0x71fbe0), h_rich);
    o_dstr = (dstr_t)make_tramp(VA(0x77fbe0), 9);
    patch_jmp(VA(0x77fbe0), h_dstr);
    o_dch = (dch_t)make_tramp(VA(0x77fb50), 7);
    patch_jmp(VA(0x77fb50), h_dch);
    o_mkfont = (mkfont_t)make_tramp(VA(0x77f060), 7);
    patch_jmp(VA(0x77f060), h_mkfont);
    o_glyph = (glyph_t)make_tramp(VA(0x77fad0), 8);
    patch_jmp(VA(0x77fad0), h_glyph);
}
