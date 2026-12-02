/* 日本語の行分け。
   ゲームの書式つき文字の行分け（0x71fbe0）は空白でしか折り返さず、空白のない日本語は
   はみ出した字で切るだけなので、行頭に「。」などが来る。
   普通の字を処理する手前（0x71fed4: cmp dx,0xd / jne 0x71fd4e）に入り、
   日本語の字の前を空白と同じ「折り返してよい位置」として記録する（禁則の字の前は記録しない）。 */
#include "fotjp.h"

/* 行頭に置かない字 */
static const wchar_t NO_HEAD[] =
    L"、。，．・：；？！ー―…‥）」』】〕〉》］｝’”〜"
    L"ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ々ゝゞヽヾ゛゜"
    L"),.!?:;]%";
/* 行末に置かない字 */
static const wchar_t NO_TAIL[] = L"（「『【〔〈《［｛‘“([";

static int is_wide(int c) { return c >= 0x2e80 || (c >= 0x2010 && c <= 0x2027); }

/* text[i] の前で折り返してよいか */
static int __cdecl can_break(int ch, const wchar_t *text, int i)
{
    int pv;
    if (i <= 0 || !text) return 0;
    pv = text[i - 1];
    if (wcschr(NO_HEAD, (wchar_t)ch) || wcschr(NO_TAIL, (wchar_t)pv)) return 0;
    if (is_wide(ch)) return 1;
    /* 日本語のすぐ後の英数字（「9mm」「AP」など）の前も切ってよい */
    if (is_wide(pv) && ch > 0x20 && ch < 0x7f) return 1;
    return 0;
}

static void *p_char = (void *)0x71fd4e;   /* 普通の字の処理 */
static void *p_cr = (void *)0x71fede;     /* \r の処理 */

static void __declspec(naked) h_wrap(void)
{
    __asm {
        cmp dx, 0xd
        je cr
        pushad
        push eax                        /* 字の位置 */
        push ebx                        /* 行の文字列 */
        movzx edx, dx
        push edx                        /* 字 */
        call can_break
        add esp, 12
        test eax, eax
        popad
        jz done
        cmp byte ptr [esi + 0x28], 0    /* 折り返しあり */
        je done
        mov [esp + 0x28], eax           /* 空白のときと同じく位置・幅・字数を覚える */
        mov [esp + 0x2c], ebp
        mov [esp + 0x30], edi
    done:
        jmp dword ptr [p_char]
    cr:
        jmp dword ptr [p_cr]
    }
}

/* 行が幅を超えて折り返すところ（0x7201e6）。両端そろえの欄（テキストログなど）では、
   折り返した行の余りを字の間に配るが、日本語の行では字の間がまばらに空いて読みにくい。
   日本語を含む行は「最後の行」の印（0x4000）を消さずに残し、左寄せのままにする。 */
static int __cdecl has_wide(const wchar_t *text, int n)
{
    int i;
    if (!text) return 0;
    for (i = 0; i < n; i++) if (is_wide(text[i])) return 1;
    return 0;
}

static void *p_over = (void *)0x7201f0;

static void __declspec(naked) h_over(void)
{
    __asm {
        mov edx, [esi + 0x10]
        mov eax, [esp + 0x28]           /* 折り返す位置（無ければ -1） */
        pushad
        mov ecx, eax
        test ecx, ecx
        jge have
        mov ecx, [esp + 0x20 + 0x14]    /* 今の字の位置 */
    have:
        push ecx
        push dword ptr [esp + 0x20 + 0x98 + 4]  /* 行の文字列 */
        call has_wide
        add esp, 8
        test eax, eax
        popad
        jnz keep
        and dh, 0xbf
    keep:
        jmp dword ptr [p_over]
    }
}

void wrap_init(void)
{
    static const BYTE chk[] = { 0x66, 0x83, 0xfa, 0x0d, 0x0f, 0x85 };
    static const BYTE chk2[] = { 0x8b, 0x56, 0x10, 0x8b, 0x44, 0x24, 0x28, 0x80, 0xe6, 0xbf };
    if (memcmp(VA(0x71fed4), chk, sizeof chk) || memcmp(VA(0x7201e6), chk2, sizeof chk2)) { jlog("wrap: code differs"); return; }
    patch_jmp(VA(0x71fed4), h_wrap);
    patch_bytes(VA(0x71fed9), "\x90\x90\x90\x90\x90", 5);
    patch_jmp(VA(0x7201e6), h_over);
    patch_bytes(VA(0x7201eb), "\x90\x90\x90\x90\x90", 5);
}
