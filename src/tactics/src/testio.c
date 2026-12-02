/* 試験用（配布版には入らない）: 窓に固有のタイトルを付ける */
#include "fotjp.h"
static HWND (WINAPI *o_CreateWindowExA)(DWORD, LPCSTR, LPCSTR, DWORD, int, int, int, int, HWND, HMENU, HINSTANCE, LPVOID);
static HWND WINAPI h_CreateWindowExA(DWORD ex, LPCSTR cls, LPCSTR title, DWORD st, int x, int y, int w, int h, HWND p, HMENU m, HINSTANCE i, LPVOID lp)
{
    HWND r = o_CreateWindowExA(ex, cls, title, st, x, y, w, h, p, m, i, lp);
    jlog("CreateWindowExA cls=%s title=%s -> %p", HIWORD(cls) ? cls : "#", title ? title : "", r);
    if (r && !p) SetWindowTextA(r, "FOTJP_TEST");
    return r;
}
#include <stdarg.h>
/* ゲームの警告（0x6d62e0、printf 形式）を記録する */
static void (__cdecl *o_warn)(const char *, ...);
static void __cdecl h_warn(const char *fmt, ...)
{
    char b[2048];
    va_list ap;
    va_start(ap, fmt);
    _vsnprintf(b, sizeof b - 1, fmt, ap);
    b[sizeof b - 1] = 0;
    va_end(ap);
    jlog("WARN %s", b);
    o_warn("%s", b);
}
void test_init(void)
{
    o_CreateWindowExA = iat_hook("user32.dll", "CreateWindowExA", h_CreateWindowExA);
    o_warn = make_tramp(VA(0x6d62e0), 10);
    patch_jmp(VA(0x6d62e0), h_warn);
}
