/* Fallout Tactics 日本語化 DLL の入口 */
#include "fotjp.h"
#include <stdarg.h>

static FILE *g_log;
HINSTANCE g_inst;
void jlog(const char *fmt, ...)
{
#ifdef FOTJP_TEST
    va_list ap;
    if (!g_log) g_log = fopen("fotjp_log.txt", "w");
    if (!g_log) return;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fputc('\n', g_log);
    fflush(g_log);
#else
    (void)fmt;
#endif
}

void patch_bytes(void *at, const void *src, int n)
{
    DWORD old;
    VirtualProtect(at, n, PAGE_EXECUTE_READWRITE, &old);
    memcpy(at, src, n);
    VirtualProtect(at, n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), at, n);
}

void patch_jmp(void *at, void *to)
{
    BYTE b[5];
    b[0] = 0xe9;
    *(DWORD *)(b + 1) = (DWORD)to - (DWORD)at - 5;
    patch_bytes(at, b, 5);
}

void patch_call(void *at, void *to)
{
    BYTE b[5];
    b[0] = 0xe8;
    *(DWORD *)(b + 1) = (DWORD)to - (DWORD)at - 5;
    patch_bytes(at, b, 5);
}

void *make_tramp(void *at, int n)
{
    BYTE *t = VirtualAlloc(NULL, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    memcpy(t, at, n);
    t[n] = 0xe9;
    *(DWORD *)(t + n + 1) = (DWORD)at + n - (DWORD)(t + n) - 5;
    return t;
}

void *iat_hook(const char *dll, const char *name, void *fn)
{
    BYTE *base = (BYTE *)GetModuleHandleA(NULL);
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    IMAGE_IMPORT_DESCRIPTOR *d = (IMAGE_IMPORT_DESCRIPTOR *)(base + nt->OptionalHeader.DataDirectory[1].VirtualAddress);
    for (; d->Name; d++) {
        IMAGE_THUNK_DATA *o, *f;
        if (lstrcmpiA((char *)base + d->Name, dll)) continue;
        o = (IMAGE_THUNK_DATA *)(base + d->OriginalFirstThunk);
        f = (IMAGE_THUNK_DATA *)(base + d->FirstThunk);
        for (; o->u1.AddressOfData; o++, f++) {
            if (o->u1.Ordinal & IMAGE_ORDINAL_FLAG) continue;
            if (!strcmp((char *)((IMAGE_IMPORT_BY_NAME *)(base + o->u1.AddressOfData))->Name, name)) {
                void *old = (void *)f->u1.Function;
                patch_bytes(&f->u1.Function, &fn, 4);
                return old;
            }
        }
    }
    return NULL;
}

/* BOS.exe（1.27、Steam/GOG）か確かめる: フォントのグリフ検索と文字列表の解析の先頭 */
static int is_bos(void)
{
    static const BYTE g1[] = {0x53, 0x8b, 0x5c, 0x24, 0x08, 0x56, 0x8b, 0xf1, 0x53, 0xe8};
    static const BYTE g2[] = {0x6a, 0xff, 0x68, 0xf2, 0x6d, 0x7f, 0x00};
    __try {
        return !memcmp(VA(0x77fad0), g1, sizeof g1) && !memcmp(VA(0x7029d0), g2, sizeof g2);
    } __except (1) { return 0; }
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD r, LPVOID p)
{
    (void)p;
    if (r == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(h);
        g_inst = h;
        proxy_init();
        if (!is_bos()) return TRUE;
        jlog("fotjp start");
#ifdef FOTJP_TEST
        /* 比べるための英語のまま起動（窓の名前だけ付ける） */
        if (GetEnvironmentVariableA("FOTJP_EN", NULL, 0)) { test_init(); return TRUE; }
#endif
        vfs_init();
        text_init();
        font_init();
        wrap_init();
        names_init();
        moviesub_init();
#ifdef FOTJP_TEST
        test_init();
#endif
    }
    return TRUE;
}
