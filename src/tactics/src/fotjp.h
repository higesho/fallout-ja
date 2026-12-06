#pragma once
#include <windows.h>
#include <stdio.h>

#define VA(x) ((BYTE *)(x))
void proxy_init(void);
void jlog(const char *fmt, ...);
void patch_bytes(void *at, const void *src, int n);
void patch_jmp(void *at, void *to);          /* at に jmp rel32 を書く */
void patch_call(void *at, void *to);         /* at の call rel32 の行き先を変える */
void *make_tramp(void *at, int n);           /* at の先頭 n バイトを移した入口を作る */
void *iat_hook(const char *dll, const char *name, void *fn);

/* ゲームの関数・データ */
typedef struct { wchar_t *p; } GStr;          /* ゲームの文字列（UTF-16、参照数つき） */

void text_init(void);
void font_init(void);
void wrap_init(void);
void names_init(void);
void moviesub_init(void);
void vfs_init(void);
int vfs_has_font(const char *stem);
#ifdef FOTJP_TEST
void test_init(void);
#endif
