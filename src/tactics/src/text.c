/* 文字列表（locale/*.txt）の本文を日本語に差し替える
   ゲームは文字列表を UTF-16 にしてから 0x7029d0 で「キー = {本文}」を読む。
   その直前に、訳のあるキーの本文だけを入れ替えた文を渡す。 */
#include "fotjp.h"

typedef struct { const char *key; const wchar_t *val; int vlen; int used; } Ent;
typedef struct { const char *path; Ent *e; int n; } TFile;

static TFile *g_files;
static int g_nfiles;

/* データ（data.c が読む）: 'FTJT' nfiles { u16 plen path u32 n { u16 klen key u32 vlen(文字数) val(UTF-16) } } */
void text_load(const BYTE *p, int size)
{
    const BYTE *end = p + size;
    int i, j;
    if (size < 8 || memcmp(p, "FTJT", 4)) return;
    g_nfiles = *(DWORD *)(p + 4);
    p += 8;
    g_files = calloc(g_nfiles, sizeof(TFile));
    for (i = 0; i < g_nfiles && p < end; i++) {
        int pl = *(WORD *)p; p += 2;
        char *path = malloc(pl + 1);
        memcpy(path, p, pl); path[pl] = 0; p += pl;
        g_files[i].path = path;
        g_files[i].n = *(DWORD *)p; p += 4;
        g_files[i].e = calloc(g_files[i].n, sizeof(Ent));
        for (j = 0; j < g_files[i].n; j++) {
            int kl = *(WORD *)p, vl;
            char *k = malloc(kl + 1);
            p += 2;
            memcpy(k, p, kl); k[kl] = 0; p += kl;
            vl = *(DWORD *)p; p += 4;
            g_files[i].e[j].key = k;
            g_files[i].e[j].val = (const wchar_t *)p;
            g_files[i].e[j].vlen = vl;
            p += vl * 2;
        }
    }
    jlog("text: %d files", g_nfiles);
}

/* ゲームのパス（"locale/game/items.txt" など）を小文字・スラッシュにそろえて探す */
static TFile *find_file(const wchar_t *w)
{
    char buf[260];
    int i, n = 0;
    const char *s;
    if (!w) return NULL;
    for (; *w && n < 259; w++) {
        wchar_t c = *w;
        if (c == '\\') c = '/';
        if (c >= 'A' && c <= 'Z') c += 32;
        buf[n++] = (char)c;
    }
    buf[n] = 0;
    s = strstr(buf, "locale/");
    if (!s) return NULL;
    for (i = 0; i < g_nfiles; i++)
        if (!strcmp(g_files[i].path, s)) return &g_files[i];
    return NULL;
}

/* 同じキーが何度も出るファイル（taunts.txt など）では、n 回目に n 番目の訳を使う */
static Ent *find_key(TFile *f, const wchar_t *k, int kl)
{
    int i, j;
    for (i = 0; i < f->n; i++) {
        const char *a = f->e[i].key;
        if (f->e[i].used) continue;
        for (j = 0; j < kl && a[j] && (wchar_t)a[j] == k[j]; j++) ;
        if (j == kl && !a[j]) { f->e[i].used = 1; return &f->e[i]; }
    }
    return NULL;
}

static int is_key_ch(wchar_t c)
{
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '.' || c == '-';
}

/* 本文を差し替えた新しい文を作る（訳がなければ NULL） */
static wchar_t *rewrite(const wchar_t *s, TFile *f)
{
    int len = (int)wcslen(s), cap = len * 3 + 1024, o = 0, i = 0, hit = 0;
    wchar_t *out = malloc(cap * sizeof(wchar_t));
    int bol = 1;
    for (hit = 0; hit < f->n; hit++) f->e[hit].used = 0;
    hit = 0;
    while (i < len) {
        wchar_t c = s[i];
        if (c == '/' && s[i + 1] == '/') {          /* 行コメント */
            while (i < len && s[i] != '\n') out[o++] = s[i++];
            continue;
        }
        if (bol && (is_key_ch(c) || (c == '{' && is_key_ch(s[i + 1])))) {
            /* キーは「name」か「{name}」 */
            int ks = i, ke, j, br = (c == '{');
            if (br) i++;
            while (i < len && is_key_ch(s[i])) i++;
            ke = i;
            if (br) {
                if (s[i] != '}') { memcpy(out + o, s + ks, (i - ks) * sizeof(wchar_t)); o += i - ks; bol = 0; continue; }
                i++;
            }
            j = i;
            while (j < len && (s[j] == ' ' || s[j] == '\t')) j++;
            if (j < len && s[j] == '=') {
                j++;
                while (j < len && (s[j] == ' ' || s[j] == '\t' || s[j] == '\r' || s[j] == '\n')) j++;
                if (j < len && s[j] == '{') {
                    int vs = j + 1, ve = vs;
                    Ent *e;
                    while (ve < len && s[ve] != '}') ve++;
                    e = ve < len ? find_key(f, s + ks + br, ke - ks - br) : NULL;
#ifdef FOTJP_TEST
                    if (e && getenv("FOTJP_MAXHIT") && hit >= atoi(getenv("FOTJP_MAXHIT"))) e = NULL;
#endif
                    if (e) {
                        if (o + (vs - ks) + e->vlen + 16 >= cap) {
                            cap = (o + (vs - ks) + e->vlen) * 2 + 1024;
                            out = realloc(out, cap * sizeof(wchar_t));
                        }
                        memcpy(out + o, s + ks, (vs - ks) * sizeof(wchar_t)); o += vs - ks;
                        memcpy(out + o, e->val, e->vlen * sizeof(wchar_t)); o += e->vlen;
                        i = ve;              /* '}' から先はそのまま */
                        hit++;
#ifdef FOTJP_TEST
                        if (getenv("FOTJP_MAXHIT")) jlog("hit %d %s", hit, e->key);
#endif
                        bol = 0;
                        continue;
                    }
                }
            }
            memcpy(out + o, s + ks, (i - ks) * sizeof(wchar_t)); o += i - ks;
            bol = 0;
            continue;
        }
        if (o + 4 >= cap) { cap *= 2; out = realloc(out, cap * sizeof(wchar_t)); }
        out[o++] = c;
        i++;
        if (c == '\n') bol = 1;
        else if (c != ' ' && c != '\t' && c != '\r') bol = 0;
    }
    out[o] = 0;
    if (!hit) { free(out); return NULL; }
    jlog("text: %s %d entries", f->path, hit);
    return out;
}

typedef char (__fastcall *parse_t)(void *, void *, const wchar_t *, GStr *);
static parse_t o_parse;

static char __fastcall h_parse(void *self, void *edx, const wchar_t *text, GStr *name)
{
    TFile *f = find_file(name ? name->p : NULL);
    wchar_t *nt;
    char r;
#ifdef FOTJP_TEST
    {
        char b[260];
        WideCharToMultiByte(CP_ACP, 0, name ? name->p : L"?", -1, b, 260, NULL, NULL);
        jlog("parse %s %s", b, f ? "(jp)" : "");
    }
#endif
    if (!f) return o_parse(self, edx, text, name);
    nt = rewrite(text, f);
    if (!nt) return o_parse(self, edx, text, name);
#ifdef FOTJP_TEST
    if (getenv("FOTJP_DUMP")) {
        static int n;
        char fn[64];
        FILE *fp;
        sprintf(fn, "fotjp_dump_%d.txt", n++);
        if ((fp = fopen(fn, "wb")) != NULL) { fwrite(nt, 2, wcslen(nt), fp); fclose(fp); }
    }
#endif
    r = o_parse(self, edx, nt, name);
    free(nt);
    return r;
}

void text_init(void)
{
    o_parse = (parse_t)make_tramp(VA(0x7029d0), 7);
    patch_jmp(VA(0x7029d0), h_parse);
}
