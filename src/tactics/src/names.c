/* 日本語を含む名前をファイル名に使えるようにする。
   ゲームは文字列（UTF-16）を CRT の wcstombs（"C" ロケール）で 1 バイト文字に直してファイルを開く。
   0x100 以上の字があると変換に失敗し、セーブ（説明が「新規セーブ」）やキャラクターの保存（名前が日本語）ができない。
   - 1 バイト文字への変換（0x6c9e40 の中の wcstombs 呼び出し 0x6c9f12）: 0x100 以上の字を "~uXXXX" と書く。
     書き込み先の大きさは字数の 2 倍なので 8 倍に広げる（0x6c9e86）。
   - 文字列への変換（mbstowcs の呼び出し 0x6c8cfa・0x6c1dc7・0x6fc07b）: "~uXXXX" を元の字に戻す。 */
#include "fotjp.h"

static int hexv(int c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

/* wcstombs と同じ形: 書いたバイト数（終わりの 0 は数えない） */
static size_t __cdecl enc_wcstombs(char *dst, const wchar_t *src, size_t n)
{
    size_t o = 0;
    static const char hx[] = "0123456789ABCDEF";
    if (!dst || !src) return 0;
    for (; *src; src++) {
        unsigned c = *src;
        if (c < 0x100) {
            if (o + 1 > n) break;
            dst[o++] = (char)c;
        } else {
            if (o + 6 > n) break;
            dst[o++] = '~'; dst[o++] = 'u';
            dst[o++] = hx[(c >> 12) & 15]; dst[o++] = hx[(c >> 8) & 15];
            dst[o++] = hx[(c >> 4) & 15]; dst[o++] = hx[c & 15];
        }
    }
    if (o < n) dst[o] = 0;
    return o;
}

/* mbstowcs と同じ形。"~uXXXX" を元の字に戻す。gstr: dst はゲームの文字列（長さが dst の 4 バイト前にある）で、戻したら長さも直す */
static size_t dec_core(wchar_t *dst, const char *src, size_t n, int gstr)
{
    size_t o = 0, i = 0;
    int esc = 0;
    if (!dst || !src) return 0;
    while (o < n && src[i]) {
        const unsigned char *s = (const unsigned char *)src + i;
        if (s[0] == '~' && s[1] == 'u' && hexv(s[2]) >= 0 && hexv(s[3]) >= 0 && hexv(s[4]) >= 0 && hexv(s[5]) >= 0) {
            dst[o++] = (wchar_t)(hexv(s[2]) << 12 | hexv(s[3]) << 8 | hexv(s[4]) << 4 | hexv(s[5]));
            i += 6;
            esc = 1;
        } else {
            dst[o++] = s[0];
            i++;
        }
    }
    if (o < n) dst[o] = 0;
    if (esc && gstr) {
        int *len = (int *)dst - 1;
        if (*len > (int)o) { size_t k; for (k = o; k < (size_t)*len; k++) dst[k] = 0; *len = (int)o; }
    }
    return o;
}

static size_t __cdecl dec_gstr(wchar_t *dst, const char *src, size_t n) { return dec_core(dst, src, n, 1); }
static size_t __cdecl dec_plain(wchar_t *dst, const char *src, size_t n) { return dec_core(dst, src, n, 0); }

static void *p_back = (void *)0x6c9e8d;

static void __declspec(naked) h_size(void)
{
    __asm {
        mov eax, [eax - 4]
        lea edx, [eax * 8 + 2]
        jmp dword ptr [p_back]
    }
}

void names_init(void)
{
    static const BYTE c1[] = { 0x8b, 0x40, 0xfc, 0x8d, 0x54, 0x00, 0x02 };
    static const BYTE c2[] = { 0xe8 };
    if (memcmp(VA(0x6c9e86), c1, sizeof c1) || memcmp(VA(0x6c9f12), c2, 1) || memcmp(VA(0x6c8cfa), c2, 1)
        || memcmp(VA(0x6c1dc7), c2, 1) || memcmp(VA(0x6fc07b), c2, 1)) {
        jlog("names: code differs");
        return;
    }
    patch_jmp(VA(0x6c9e86), h_size);
    patch_bytes(VA(0x6c9e8b), "\x90\x90", 2);
    patch_call(VA(0x6c9f12), enc_wcstombs);
    patch_call(VA(0x6c8cfa), dec_gstr);
    patch_call(VA(0x6c1dc7), dec_plain);
    patch_call(VA(0x6fc07b), dec_plain);
}
