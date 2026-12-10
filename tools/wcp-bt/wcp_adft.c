/* WCP-ADFT: read-only O8 module-clock probe for UGZZF on P0254T.
 *
 * A required dispatcher read precedes four cached SYSTIM time-block reads.
 * The module clock is compared with WA elapsed time to determine whether the
 * module booted during the observed MIB restart. Only 0xADF0 reads are sent.
 * Rounds begin after 0xA503 and become eligible after 300 and 900 seconds.
 * One request is outstanding at a time; errors stop the probe.
 * Expected dispatcher bytes are generated privately from the exact image.
 * HIF declarations and registration derive from MIB STD2 WirelessBridge
 * (Copyright (c) 2026 MIB STD2 WirelessBridge contributors, MIT); see
 * third_party/mib-std2-wirelessbridge-LICENSE.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"
#include "adft_expected.h"

#define OPC_ADF0 0xadf0u
#define OPC_ERR 0xa0feu
#define OPC_AP_START 0xa503u
#define GROUP_WIFI 10
#define TIMEOUT_MS 10000u
#define ROUND2_S 300u
#define ROUND3_S 900u
#define ROUNDS 3u
#define HEX_LINE 64u

#define TIMEBLK 0x1c04feb8u /* kernel time block */
#define TIMELEN 32u
#define T_LO 24u /* low SYSTIM word, u32 BE */
#define T_HI 28u /* high SYSTIM word, u16 BE */

/* Read kind */
#define K_MUST 1u /* match image or stop */
#define K_TIME 2u /* log time block and delta */

struct adf_read {
    uint32_t addr;
    uint16_t len;
    uint8_t kind;
    uint8_t round;
    const uint8_t *expect;
};

/* Fixed O8 read list. */
static const struct adf_read LIST[] = {
    {0x1c110178u, 64, K_MUST, 1, ADFT_EXP_DISP}, /* cached dispatcher as in E0/E1 */
    {TIMEBLK, TIMELEN, K_TIME, 1, 0},
    {TIMEBLK, TIMELEN, K_TIME, 1, 0},            /* immediate second sample checks clock movement */
    {TIMEBLK, TIMELEN, K_TIME, 2, 0},
    {TIMEBLK, TIMELEN, K_TIME, 3, 0},
};
#define NLIST (sizeof(LIST) / sizeof(LIST[0]))
_Static_assert(sizeof(ADFT_EXP_DISP) == 64, "expected dispatcher window has wrong size");

enum { IDLE, WAITING, PAUSE, DONE };

static void *g_handler;
static uint32_t g_in_rx;
static uint32_t g_state;
static uint32_t g_round;
static uint32_t g_next;
static uint32_t g_reqs;
static uint32_t g_sent_ms;
static uint32_t g_start_ms; /* ftime at WA registration */
static uint32_t g_r1_end_ms;
static uint32_t g_have_prev;
static uint32_t g_prev_hi, g_prev_lo, g_prev_ms;

static void hex(char *out, const uint8_t *p, uint32_t n) {
    static const char digits[] = "0123456789abcdef";
    uint32_t i;
    for (i = 0; i < n; i++) {
        out[2 * i] = digits[p[i] >> 4];
        out[2 * i + 1] = digits[p[i] & 15];
    }
    out[2 * n] = 0;
}

struct wcp_timeb {
    uint32_t time;
    uint16_t millitm;
    int16_t timezone;
    int16_t dstflag;
    uint16_t pad;
    uint32_t spare[4];
};
typedef int (*ftime_fn)(struct wcp_timeb *);
static uint32_t now_ms(void) {
    struct wcp_timeb t = {0, 0, 0, 0, 0, {0, 0, 0, 0}};
    ((ftime_fn)WA_FTIME)(&t);
    return t.time * 1000u + (t.millitm < 1000u ? t.millitm : 0u);
}

static uint32_t be32(const uint8_t *p) {
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}

static void finish(void *hl, const char *why) {
    g_state = DONE;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT finished in round %u after %u requests: %s\n", g_round, g_reqs, why);
}

static void dump(void *hl, uint32_t addr, const uint8_t *p, uint32_t len) {
    char text[2 * HEX_LINE + 1];
    uint32_t i;
    for (i = 0; i < len; i += HEX_LINE) {
        uint32_t n = len - i < HEX_LINE ? len - i : HEX_LINE;
        hex(text, p + i, n);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u 0x%08x+%03x %s\n", g_round, addr, i, text);
    }
}

static int seek(void) {
    while (g_next < NLIST && LIST[g_next].round != g_round)
        g_next++;
    return g_next < NLIST;
}

static void send_read(void *hl) {
    uint32_t addr = LIST[g_next].addr;
    uint16_t len = LIST[g_next].len;
    struct hif_param sp[2] = {{&addr, 4, 0}, {&len, 2, 0}};
    g_state = WAITING;
    g_sent_ms = now_ms();
    g_reqs++;
    BuildAndQueueMessage(hl, OPC_ADF0, 2u, sp, 0);
}

static void start_round(void *hl, uint32_t round) {
    g_round = round;
    g_next = 0;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT round %u begins, wa_ms=%u\n", round, now_ms() - g_start_ms);
    if (seek())
        send_read(hl);
    else
        finish(hl, "empty round");
}

static void advance(void *hl) {
    g_next++;
    if (seek()) {
        send_read(hl);
        return;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT round %u complete\n", g_round);
    if (g_round == 1)
        g_r1_end_ms = now_ms();
    if (g_round >= ROUNDS)
        finish(hl, "all reads complete");
    else
        g_state = PAUSE;
}

static void on_time(void *hl, const uint8_t *d, uint32_t ms) {
    uint32_t lo = be32(d + T_LO), hi = (uint32_t)d[T_HI] << 8 | d[T_HI + 1];
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u #%u systim=0x%04x%08x low=%u wa_ms=%u\n", g_round, g_next + 1, hi, lo, lo,
        ms - g_start_ms);
    if (g_have_prev)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u #%u since prior read: ticks=%u ms=%u high_same=%u\n", g_round,
            g_next + 1, lo - g_prev_lo, ms - g_prev_ms, hi == g_prev_hi);
    g_have_prev = 1;
    g_prev_hi = hi, g_prev_lo = lo, g_prev_ms = ms;
}

/* Raw 0xADF0 reply payload: [length u16 BE][data]. */
static void on_read_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_read *r;
    const uint8_t *d = p + 2;
    uint32_t len, i, diff = 0, first = 0, ms = now_ms();
    if (g_state != WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT unexpected reply 0xadf0 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf0");
        return;
    }
    r = &LIST[g_next];
    len = n >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0;
    if (n < 2 || len != r->len || n != 2u + len) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u #%u reply length %u (field %u), expected %u\n", g_round, g_next + 1, n,
            len, (uint32_t)r->len);
        finish(hl, "invalid reply length");
        return;
    }
    if (r->kind == K_TIME) {
        on_time(hl, d, ms);
        dump(hl, r->addr, d, len);
        advance(hl);
        return;
    }
    for (i = 0; i < len; i++)
        if (d[i] != r->expect[i] && !diff++)
            first = i;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u #%u address=0x%08x length=%u %s\n", g_round, g_next + 1, r->addr, len,
        diff ? "different" : "matched image");
    if (diff) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u #%u %u byte(s) differ, first at +%u\n", g_round, g_next + 1, diff,
            first);
        dump(hl, r->addr, d, len);
        finish(hl, "mismatch");
        return;
    }
    advance(hl);
}

static void adf_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    (void)ctx;
    (void)opcode;
    (void)count;
    (void)node; /* Raw processing occurs in wcp_rx independently of schema decoding. */
}

static uint32_t opcode_of(void *hl, const uint8_t *buf, uint32_t len, uint32_t *offset) {
    uint32_t prefix = (*(const volatile uint8_t *)((const char *)hl + WA_ASIP_PREFIX)) ? 3u : 0u;
    if (!buf || len < prefix + 4u)
        return 0;
    *offset = prefix;
    return (uint32_t)buf[prefix] | ((uint32_t)buf[prefix + 1] << 8);
}

static void wcp_register(void *handler) {
    void *hl = HL_OF(handler);
    g_handler = handler;
    g_start_ms = now_ms();
    /* Match WA parameter types: 4 = u32, 2 = u16, 17/13 = raw data. */
    RegisterCmd(hl, OPC_ADF0, 0, GROUP_WIFI, "(4 address, 2 length)");
    UpdateCmd(hl, OPC_ADF0, 0, "WCP_ADF0_REQ", "address=%#x, length=%d", 0);
    RegisterCmd(hl, OPC_ADF0, 1, GROUP_WIFI, "(17, 13 data)");
    UpdateCmd(hl, OPC_ADF0, 1, "WCP_ADF0_CFM", "len=%d", 0);
    RegisterHandler(hl, OPC_ADF0, (void *)adf_cb);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT registered, %u reads, time block 0x%08x, rounds after %u/%u s\n",
        (uint32_t)NLIST, TIMEBLK, ROUND2_S, ROUND3_S);
}

#ifndef WCP_HOSTTEST /* Host test calls wcp_register_entry directly. */
/* Registration detour: r0 = HifHandler; call stock registration first. */
__attribute__((naked)) void waa_wa_entry(void) {
    __asm__ volatile("push {r0-r3,r12,lr}\n"
                     "ldr r12,=" WAA_STRING(WA_REGISTER_CALLBACKS) "\n"
                     "blx r12\n"
                     "ldr r0,[sp]\n"
                     "bl wcp_register_entry\n"
                     "pop {r0-r3,r12,lr}\n"
                     "bx lr\n");
}
#endif
void wcp_register_entry(void *handler) { wcp_register(handler); }

/* ParseMessage detour with the stock signature. */
typedef uint16_t *(*parse_fn)(uint16_t *, void *, const uint8_t *, uint32_t, uint32_t);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag) {
    uint32_t offset = 0, opcode = 0, payload = 0;
    const uint8_t *p;
    int top = !flag && !g_in_rx && g_handler && HL_OF(g_handler) == hl;
    if (top) {
        opcode = opcode_of(hl, buf, len, &offset);
        if (opcode)
            payload = (uint32_t)buf[offset + 2] | ((uint32_t)buf[offset + 3] << 8);
        if (len != offset + 4u + payload)
            opcode = 0;
    }
    g_in_rx++;
    uint16_t *result = ((parse_fn)WA_PARSE)(out, hl, buf, len, flag);
    g_in_rx--;
    if (!top || !opcode || g_state == DONE)
        return result;
    p = buf + offset + 4u;
    if (opcode == OPC_ADF0) {
        on_read_reply(hl, p, payload);
    } else if (opcode == OPC_ERR && g_state == WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT R%u #%u 0xa0fe status=%u opcode=0x%04x\n", g_round, g_next + 1,
            payload >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0xffffu,
            payload >= 4 ? ((uint32_t)p[2] << 8 | p[3]) : 0u);
        finish(hl, "error reply 0xa0fe");
    } else if (opcode == OPC_AP_START && g_state == IDLE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFT saw 0xa503, wa_ms=%u\n", now_ms() - g_start_ms);
        start_round(hl, 1);
    } else if (g_state == WAITING && now_ms() - g_sent_ms > TIMEOUT_MS) {
        finish(hl, "no reply within 10 s");
    } else if (g_state == PAUSE) {
        uint32_t waited = now_ms() - g_r1_end_ms;
        if ((g_round == 1 && waited >= ROUND2_S * 1000u) || (g_round == 2 && waited >= ROUND3_S * 1000u))
            start_round(hl, g_round + 1);
    }
    return result;
}

#ifndef WCP_HOSTTEST
/* Freestanding helpers used by Clang for structure initialization. */
void __aeabi_memclr4(void *p, unsigned n) {
    volatile unsigned char *d = p;
    while (n--)
        *d++ = 0;
}
void __aeabi_memclr(void *p, unsigned n) { __aeabi_memclr4(p, n); }
void __aeabi_memclr8(void *p, unsigned n) { __aeabi_memclr4(p, n); }
void __aeabi_memcpy(void *p, const void *q, unsigned n) {
    volatile unsigned char *d = p;
    const volatile unsigned char *s = q;
    while (n--)
        *d++ = *s++;
}
void __aeabi_memcpy4(void *p, const void *q, unsigned n) { __aeabi_memcpy(p, q, n); }
void __aeabi_memcpy8(void *p, const void *q, unsigned n) { __aeabi_memcpy(p, q, n); }
#endif
