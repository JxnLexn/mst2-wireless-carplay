/* Host simulation for Phase E3. It serves module-image reads, a mutable
 * router table, and synthetic RAM. Only sequential code writes and one-word
 * entry/restore values are accepted. The AP-start hook is called directly.
 */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "adfe_expected.h"

void wcp_register_entry(void *handler);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag);
void *wcp_ap_hook(uint8_t *dst, const uint8_t *src, uint32_t n);

#define TARGET 0x3c126000u
#define AREA 768u
#define TABLE 0x1c1243ecu
#define ENTRY 0x1c1243f0u
#define ORIG 0x1c11d3d8u
static uint8_t *img;
static long img_len;
static uint64_t clock_ms = 1000000;
static int pending;
static uint32_t req_code, req_addr, req_arg, requests, writes, entry_writes, next_word, memcpys;
static const char *scenario;
static uint8_t hl_mem[64];
static void *handler[1] = {hl_mem};
static uint8_t ram[AREA], ram0[AREA], tab[124], tab0[124];
static int stall;

static int is(const char *s) { return !strcmp(scenario, s); }

void test_register_cmd(void *hl, uint32_t opcode, int kind, int group, const char *schema) {
    printf("TEST RegisterCmd 0x%04x kind=%d group=%d %s\n", opcode, kind, group, schema);
}
void test_update_cmd(void *hl, uint32_t opcode, int kind, const char *name, const char *fmt, int ms) {}
void test_register_handler(void *hl, uint32_t opcode, void *func) {}
void test_log(void *obj, int level, const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
}
struct tb {
    uint32_t time;
    uint16_t millitm;
};
int test_ftime(void *t) {
    struct tb *p = t;
    p->time = (uint32_t)(clock_ms / 1000);
    p->millitm = (uint16_t)(clock_ms % 1000);
    return 0;
}
uint16_t *test_parse(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag) { return out; }
void *test_memcpy(void *dst, const void *src, uint32_t n) {
    memcpys++;
    return memcpy(dst, src, n);
}

static uint32_t be32(const uint8_t *p) {
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}
static void put32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v >> 24), p[1] = (uint8_t)(v >> 16), p[2] = (uint8_t)(v >> 8), p[3] = (uint8_t)v;
}
static uint32_t entry(void) { return be32(tab + (ENTRY - TABLE)); }

struct param {
    const void *ptr;
    uint16_t size;
    uint16_t pad;
};
void test_queue(void *hl, uint32_t code, uint32_t count, const void *params, char flag) {
    const struct param *p = params;
    int ok = count == 2 && p[0].size == 4 &&
             ((code == 0xadf0 && p[1].size == 2) || (code == 0xadf4 && p[1].size == 4));
    if (!ok) {
        printf("TEST FAIL unexpected request 0x%04x\n", code);
        exit(2);
    }
    if (pending) {
        printf("TEST FAIL second request pending\n");
        exit(2);
    }
    req_code = code;
    req_addr = *(const uint32_t *)p[0].ptr;
    req_arg = code == 0xadf4 ? *(const uint32_t *)p[1].ptr : *(const uint16_t *)p[1].ptr;
    pending = 1;
    requests++;
    if (code == 0xadf4) {
        writes++;
        if (req_addr == ENTRY) {
            entry_writes++;
            if (req_arg != TARGET && req_arg != ORIG) {
                printf("TEST FAIL entry value 0x%08x\n", req_arg);
                exit(2);
            }
            printf("TEST entry %u := 0x%08x\n", entry_writes, req_arg);
            return;
        }
        if (req_addr != TARGET + 4u * next_word || req_addr % 4u || req_addr >= TARGET + ADFE_CODE_LEN) {
            printf("TEST FAIL write target 0x%08x (expected 0x%08x)\n", req_addr, TARGET + 4u * next_word);
            exit(2);
        }
        next_word++;
    } else {
        if (req_addr != 0x1c110178u && req_addr != 0x3c110178u && req_addr != TABLE &&
            !(req_addr >= TARGET && req_addr < TARGET + AREA)) {
            printf("TEST FAIL read target 0x%08x\n", req_addr);
            exit(2);
        }
    }
}

static uint32_t source(uint32_t a) {
    if (a >= 0x3c000000u && a < 0x3c200000u)
        a -= 0x20000000u;
    if (a >= 0x1c10ffbcu && a < 0x1c1243a4u)
        return a - 0x1c10ffbcu + 0x1838effcu;
    if (a >= 0x1c1243a4u && a < 0x1c124492u)
        return a - 0x1c1243a4u + 0x183a33e4u;
    return 0;
}

static void module_read(uint32_t a, uint32_t n, uint8_t *out) {
    uint32_t i, src = source(a);
    for (i = 0; i < n; i++) {
        if (a >= TARGET && a + i < TARGET + AREA)
            out[i] = ram[a - TARGET + i];
        else if (a == TABLE && i < sizeof tab)
            out[i] = tab[i];
        else
            out[i] = src ? img[src - 0x18010000u + i] : 0x55;
    }
}

static void module_write(uint32_t a, uint32_t v) {
    if (a == ENTRY) {
        put32(tab + (ENTRY - TABLE), v);
        return;
    }
    put32(ram + (a - TARGET), v);
}

static void deliver(const uint8_t *msg, uint32_t len) { wcp_rx(0, hl_mem, msg, len, 0); }

static void noise(void) {
    uint8_t m[4] = {0x01, 0x01, 0, 0};
    deliver(m, 4);
}

static void ap_reply(void) {
    uint8_t ap[4 + 13] = {0x03, 0xa5, 13, 0};
    deliver(ap, sizeof ap);
}


static uint8_t apmsg[0xac + 8 + 8];
static void hook(uint32_t n, int real) {
    static const uint8_t src[16] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16};
    uint32_t before = memcpys;
    void *r;
    memset(apmsg, 0, sizeof apmsg);
    if (real)
        apmsg[0] = 0x03, apmsg[1] = 0xa5;
    r = wcp_ap_hook(apmsg + 0xac, src, n);
    printf("TEST hook n=%u %s: return %s, memcpy %s\n", n, real ? "0xa503" : "fremd",
           r == apmsg + 0xac ? "destination" : "WRONG",
           memcpys == before + 1 && !memcmp(apmsg + 0xac, src, n) ? "once and complete" : "FALSCH");
}

static void counters_tick(void) {
    uint8_t *c = ram + ADFE_CNT_OFF;
    if (entry() != TARGET)
        return;
    put32(c, be32(c) + 50);
    put32(c + 4, be32(c + 4) + 2);
    put32(c + 8, be32(c + 8) + 2);
}

static void serve(void) {
    static uint8_t m[4 + 2 + 256];
    while (pending) {
        if (stall) {
            stall = 0;
            return;
        }
        pending = 0;
        clock_ms += 20;
        if (req_code == 0xadf4) {
            uint8_t st = 0;
            if (is("status") && writes == 50)
                st = 1;
            if (is("entry_status") && req_addr == ENTRY)
                st = 1;
            if (is("restore_status") && req_addr == ENTRY && req_arg == ORIG)
                st = 1;
            if (is("error") && req_addr == ENTRY) {
                uint8_t e[8] = {0xfe, 0xa0, 4, 0, 0, 1, 0xad, 0xf4};
                deliver(e, 8);
                continue;
            }
            if (!st)
                module_write(req_addr, req_arg);
            if (is("ap_reply_first") && req_addr == ENTRY && req_arg == TARGET)
                ap_reply();
            if (is("late_ap") && writes == 50)
                hook(8, 1);
            uint8_t r[6] = {0xf4, 0xad, 2, 0, 0, st};
            deliver(r, 6);
            continue;
        }
        uint32_t n = req_arg;
        m[0] = 0xf0, m[1] = 0xad, m[2] = (uint8_t)(n + 2), m[3] = (uint8_t)((n + 2) >> 8);
        m[4] = (uint8_t)(n >> 8), m[5] = (uint8_t)n;
        module_read(req_addr, n, m + 6);
        deliver(m, 6 + n);
    }
}


static uint64_t ap_ms;
static void at(uint32_t t, int pass) {
    uint32_t r0;
    clock_ms = ap_ms + (uint64_t)t * 1000u - 1000u;
    counters_tick();
    noise();
    serve();
    r0 = requests;
    if ((is("code_change") || is("restore_status")) && pass == 2)
        ram[100] ^= 0x01;
    if (is("counter_change") && pass == 3)
        put32(ram + ADFE_CNT_OFF + 8, 0);
    if (is("inconsistent") && pass == 3)
        put32(ram + ADFE_CNT_OFF + 20, 1000000);
    if (is("table_change") && pass == 2)
        tab[20] ^= 0x01;
    if (is("live_timeout") && pass == 2)
        stall = 1;
    clock_ms += 1500;
    noise();
    serve();
    printf("TEST check %u at %u s: before %u, after %u requests\n", pass, t, r0, requests);
    if (is("live_timeout") && pass == 2) {
        clock_ms += 10001;
        noise();
        serve();
    }
}

static void tail(void) {
    clock_ms += 7200000;
    counters_tick();
    noise();
    hook(8, 1);
    ap_reply();
    serve();
    printf("TEST at end: %u requests, %u write commands, %u entry writes\n", requests, writes, entry_writes);
    printf("TEST entry 0x%08x\n", entry());
    printf("TEST other table bytes %s\n",
           memcmp(tab, tab0, 4) || memcmp(tab + 8, tab0 + 8, sizeof tab - 8) ? "changed" : "matches image");
    printf("TEST code area %s\n",
           memcmp(ram, ADFE_CODE, ADFE_CNT_OFF) ||
                   memcmp(ram + ADFE_CNT_OFF + 4u * ADFE_CNT_N, ADFE_CODE + ADFE_CNT_OFF + 4u * ADFE_CNT_N,
                          ADFE_CODE_LEN - ADFE_CNT_OFF - 4u * ADFE_CNT_N)
               ? "differs from code"
               : "matches code");
    printf("TEST trailing bytes %s\n",
           memcmp(ram + ADFE_CODE_LEN, ram0 + ADFE_CODE_LEN, AREA - ADFE_CODE_LEN) ? "changed" : "unchanged");
}

int main(int argc, char **argv) {
    static const uint32_t live[] = {0, 60, 300, 900, 1800, 3600};
    FILE *f;
    uint32_t i, x = 0x12345678u;
    if (argc < 3)
        return 2;
    scenario = argv[2];
    f = fopen(argv[1], "rb");
    if (!f)
        return 2;
    fseek(f, 0, SEEK_END);
    img_len = ftell(f);
    fseek(f, 0, SEEK_SET);
    img = malloc(img_len);
    if (fread(img, 1, img_len, f) != (size_t)img_len)
        return 2;
    fclose(f);
    for (i = 0; i < AREA; i++) {
        x = x * 1103515245u + 12345u;
        ram[i] = (uint8_t)(x >> 16);
    }
    memcpy(ram0, ram, sizeof ram);
    memcpy(tab, img + source(TABLE) - 0x18010000u, sizeof tab);
    memcpy(tab0, tab, sizeof tab);
    if (is("table_initial"))
        tab[6] ^= 0x01;
    wcp_register_entry(handler);
    if (is("early_ap"))
        hook(8, 1);
    noise();
    serve();
    printf("TEST after round 1: %u requests, %u write commands\n", requests, writes);
    clock_ms += 13000;
    noise();
    serve();
    printf("TEST before AP start: %u requests\n", requests);
    if (is("bad_hook")) {
        hook(16, 1);
        hook(8, 0);
        printf("TEST after foreign hook calls: %u requests\n", requests);
    }
    hook(8, 1);
    if (is("entry_timeout")) {
        stall = 1;
        serve();
        clock_ms += 10001;
        noise();
        serve();
        tail();
        return 0;
    }
    serve();
    printf("TEST after entry: %u requests, entry 0x%08x\n", requests, entry());
    if (is("ap_no_reply")) {
        clock_ms += 59000;
        noise();
        serve();
        printf("TEST without 0xa503 after 59 s: %u requests\n", requests);
        clock_ms += 2000;
        noise();
        serve();
        printf("TEST without 0xa503 after 61 s: %u requests\n", requests);
        tail();
        return 0;
    }
    if (!is("ap_reply_first"))
        ap_reply();
    ap_ms = clock_ms;
    serve();
    printf("TEST check 1 at 0 s: %u requests\n", requests);
    if (is("second_ap")) {
        hook(8, 1);
        ap_reply();
        serve();
        printf("TEST after second AP start: %u requests\n", requests);
    }
    for (i = 1; i < sizeof live / sizeof live[0]; i++)
        at(live[i], (int)i + 1);
    tail();
    return 0;
}
