/* DLL に入れたデータを読む。日本語フォントの PNG は一時フォルダに書き出し、
   ゲームが core/gui/font/jp/... を開くときにそちらへ向ける（ゲームのフォルダは変えない）。 */
#include "fotjp.h"

extern HINSTANCE g_inst;
void text_load(const BYTE *p, int size);
void font_load_chars(const BYTE *p, int size);

typedef struct { char name[56]; DWORD off, size; } Sec;
static const BYTE *g_blob;
static const Sec *g_sec;
static int g_nsec;
static char g_cache[MAX_PATH];

static const Sec *sec(const char *name)
{
    int i;
    for (i = 0; i < g_nsec; i++) if (!strcmp(g_sec[i].name, name)) return &g_sec[i];
    return NULL;
}

int vfs_has_font(const char *stem)
{
    char n[64];
    sprintf(n, "png:%s_0.png", stem);
    return sec(n) != NULL;
}

static HANDLE (WINAPI *o_CreateFileA)(LPCSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);

static HANDLE WINAPI h_CreateFileA(LPCSTR n, DWORD a, DWORD s, LPSECURITY_ATTRIBUTES sa, DWORD c, DWORD f, HANDLE t)
{
    HANDLE r;
    const char *p = n;
    char low[MAX_PATH];
    int i;
    for (i = 0; n[i] && i < MAX_PATH - 1; i++) low[i] = (n[i] == '\\') ? '/' : (char)tolower((BYTE)n[i]);
    low[i] = 0;
    /* 差し替えるファイル（data の "file:<core からの相対パス>"）。一時フォルダに / を _ にした名前で置いてある */
    if ((p = strstr(low, "/core/")) != NULL && g_cache[0] && strlen(p + 6) < 70) {
        char sn[80];
        sprintf(sn, "file:%s", p + 6);
        if (sec(sn)) {
            char path[MAX_PATH], *q;
            sprintf(path, "%s\\f_%s", g_cache, p + 6);
            for (q = path + strlen(g_cache) + 1; *q; q++) if (*q == '/') *q = '_';
            r = o_CreateFileA(path, a, s, sa, c, f, t);
            jlog("CreateFileA %s -> %s %p", n, path, r);
            return r;
        }
    }
    if ((p = strstr(low, "/gui/font/jp/")) != NULL && g_cache[0]) {
        char path[MAX_PATH];
        sprintf(path, "%s\\%s", g_cache, p + 13);
        r = o_CreateFileA(path, a, s, sa, c, f, t);
        jlog("CreateFileA %s -> %s %p", n, path, r);
        return r;
    }
    r = o_CreateFileA(n, a, s, sa, c, f, t);
#ifdef FOTJP_TEST
    jlog("CreateFileA %s -> %p", n, r);
#endif
    return r;
}

/* フォントの PNG を一時フォルダへ（中身が同じなら書き直さない） */
static void write_cache(void)
{
    char tmp[MAX_PATH];
    DWORD h = 2166136261u;
    int i, j;
    for (i = 0; i < g_nsec; i++)
        for (j = 0; j < (int)g_sec[i].size; j += 61) h = (h ^ g_blob[g_sec[i].off + j]) * 16777619u;
    GetTempPathA(MAX_PATH, tmp);
    sprintf(g_cache, "%sfotjp_%08x", tmp, h);
    CreateDirectoryA(g_cache, NULL);
    for (i = 0; i < g_nsec; i++) {
        char path[MAX_PATH];
        HANDLE fh;
        DWORD wr;
        WIN32_FILE_ATTRIBUTE_DATA fa;
        if (!strncmp(g_sec[i].name, "file:", 5)) {
            char *q;
            sprintf(path, "%s\\f_%s", g_cache, g_sec[i].name + 5);
            for (q = path + strlen(g_cache) + 1; *q; q++) if (*q == '/') *q = '_';
        } else if (!strncmp(g_sec[i].name, "png:", 4)) {
            sprintf(path, "%s\\%s", g_cache, g_sec[i].name + 4);
        } else continue;
        if (GetFileAttributesExA(path, GetFileExInfoStandard, &fa) && fa.nFileSizeLow == g_sec[i].size) continue;
        fh = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
        if (fh == INVALID_HANDLE_VALUE) { jlog("cache write fail %s", path); continue; }
        WriteFile(fh, g_blob + g_sec[i].off, g_sec[i].size, &wr, NULL);
        CloseHandle(fh);
    }
    jlog("cache %s", g_cache);
}

void vfs_init(void)
{
    HRSRC r = FindResourceA(g_inst, MAKEINTRESOURCEA(1), (LPCSTR)RT_RCDATA);
    const Sec *s;
    if (r) {
        g_blob = LockResource(LoadResource(g_inst, r));
        if (g_blob && !memcmp(g_blob, "FTJP", 4)) {
            g_nsec = *(DWORD *)(g_blob + 4);
            g_sec = (const Sec *)(g_blob + 8);
        }
    }
    jlog("data: %d sections", g_nsec);
    if ((s = sec("text")) != NULL) text_load(g_blob + s->off, s->size);
    if ((s = sec("chars")) != NULL) font_load_chars(g_blob + s->off, s->size);
    write_cache();
    o_CreateFileA = iat_hook("kernel32.dll", "CreateFileA", h_CreateFileA);
}
