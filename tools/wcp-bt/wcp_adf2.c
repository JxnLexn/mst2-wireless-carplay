/* WCP-ADF2: read-only E0 L2 probe for UGZZF on P0254T.
 *
 * The two opening reads compare cached and uncached dispatcher aliases with
 * image-derived bytes. Subsequent reads inspect the router table, original
 * handler, task IDs, and 20 candidate RAM windows in three rounds. The probe
 * sends only opcode 0xADF0. Expected bytes are generated from a user-supplied
 * exact module image into adf2_expected.h in a private build directory.
 *
 * Rounds begin after AP-start reply 0xA503, then no earlier than 300 and
 * 900 seconds after round 1. Timing checks happen on incoming HIF messages.
 * The probe stops on a required mismatch, 0xA0FE, bad reply length, or a
 * 10-second observed timeout. Its raw memory logs must remain private.
 * HIF declarations and the registration pattern derive from MIB STD2
 * WirelessBridge (Copyright (c) 2026 MIB STD2 WirelessBridge contributors,
 * MIT); see third_party/mib-std2-wirelessbridge-LICENSE.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"
#include "adf2_expected.h"

#define OPC_ADF0 0xadf0u
#define OPC_ERR 0xa0feu
#define OPC_AP_START 0xa503u
#define GROUP_WIFI 10
#define TIMEOUT_MS 10000u
#define ROUND2_S 300u
#define ROUND3_S 900u
#define ROUNDS 3u
#define WIN 256u
#define HEX_LINE 64u

/* Read kind */
#define K_MUST 1u   /* match image or stop */
#define K_LOG 2u    /* compare with image and log */
#define K_INFO 3u   /* no expected bytes; log content */
#define K_STABLE 4u /* retain round 1 and compare later */

/* Round bit mask */
#define R1 1u
#define R123 7u

struct adf_read {
    uint32_t addr;
    uint16_t len;
    uint8_t kind;
    uint8_t rounds;
    const uint8_t *expect;
};

/* E0 L2 window order. */
static const struct adf_read LIST[] = {
    {0x1c110178u, 64, K_MUST, R1, ADF2_EXP_DISP},   /* cached dispatcher */
    {0x3c110178u, 64, K_MUST, R1, ADF2_EXP_DISP},   /* same bytes via uncached alias */
    {0x1c1243ecu, 124, K_LOG, R123, ADF2_EXP_TAB},  /* router jump table, Flash source 0x183a342c */
    {0x1c11d3d8u, 64, K_LOG, R1, ADF2_EXP_HIP},     /* HipReq handler, Flash source 0x1839c418 */
    {0x1c0e2b10u, 16, K_INFO, R1, 0},               /* task IDs */
    {0x3c124c00u, WIN, K_STABLE, R123, 0},          /* candidate: first full window */
    {0x3c126000u, WIN, K_STABLE, R123, 0},          /* proposed code window, 16 reads */
    {0x3c126100u, WIN, K_STABLE, R123, 0},
    {0x3c126200u, WIN, K_STABLE, R123, 0},
    {0x3c126300u, WIN, K_STABLE, R123, 0},
    {0x3c126400u, WIN, K_STABLE, R123, 0},
    {0x3c126500u, WIN, K_STABLE, R123, 0},
    {0x3c126600u, WIN, K_STABLE, R123, 0},
    {0x3c126700u, WIN, K_STABLE, R123, 0},
    {0x3c126800u, WIN, K_STABLE, R123, 0},
    {0x3c126900u, WIN, K_STABLE, R123, 0},
    {0x3c126a00u, WIN, K_STABLE, R123, 0},
    {0x3c126b00u, WIN, K_STABLE, R123, 0},
    {0x3c126c00u, WIN, K_STABLE, R123, 0},
    {0x3c126d00u, WIN, K_STABLE, R123, 0},
    {0x3c126e00u, WIN, K_STABLE, R123, 0},
    {0x3c126f00u, WIN, K_STABLE, R123, 0},
    {0x3c128000u, WIN, K_STABLE, R123, 0},          /* candidate: upper middle */
    {0x3c129f00u, WIN, K_STABLE, R123, 0},          /* candidate: last window before buffers */
    {0x3c13f000u, WIN, K_STABLE, R123, 0},          /* boot stack fallback */
};
#define NLIST (sizeof(LIST) / sizeof(LIST[0]))
#define NSTABLE 20u
_Static_assert(sizeof(ADF2_EXP_DISP) == 64 && sizeof(ADF2_EXP_TAB) == 124 && sizeof(ADF2_EXP_HIP) == 64,
               "expected windows do not match the read list");

enum { IDLE, WAITING, PAUSE, DONE };

static void *g_handler;
static uint32_t g_in_rx;
static uint32_t g_state;   /* IDLE until 0xA503, then WAITING, PAUSE, or DONE */
static uint32_t g_round;   /* 1..ROUNDS */
static uint32_t g_next;    /* index into LIST */
static uint32_t g_reads;   /* total requests sent */
static uint32_t g_sent_ms;
static uint32_t g_r1_end_ms;
static uint32_t g_changed; /* changed windows in the current round */
static uint8_t g_keep[NSTABLE][WIN];

static void hex(char *out, const uint8_t *p, uint32_t n) {
    static const char digits[] = "0123456789abcdef";
    uint32_t i;
    for (i = 0; i < n; i++) {
        out[2 * i] = digits[p[i] >> 4];
        out[2 * i + 1] = digits[p[i] & 15];
    }
    out[2 * n] = 0;
}

/* QNX timeb with extra space, following wcp_bt.c. */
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

static uint32_t stable_slot(uint32_t idx) {
    uint32_t i, n = 0;
    for (i = 0; i < idx; i++)
        if (LIST[i].kind == K_STABLE)
            n++;
    return n;
}

static void finish(void *hl, const char *why) {
    g_state = DONE;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 finished in round %u after %u requests: %s\n", g_round, g_reads, why);
}

/* Log uniform windows compactly; otherwise use 64-byte hex lines. */
static void dump(void *hl, uint32_t addr, const uint8_t *p, uint32_t len) {
    char text[2 * HEX_LINE + 1];
    uint32_t i, uniform = 1;
    for (i = 1; i < len; i++)
        if (p[i] != p[0])
            uniform = 0;
    if (uniform) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u 0x%08x all %u bytes = 0x%02x\n", g_round, addr, len,
            (uint32_t)p[0]);
        return;
    }
    for (i = 0; i < len; i += HEX_LINE) {
        uint32_t n = len - i < HEX_LINE ? len - i : HEX_LINE;
        hex(text, p + i, n);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u 0x%08x+%03x %s\n", g_round, addr, i, text);
    }
}

/* Find the next read in this round; return zero when complete. */
static int seek(void) {
    while (g_next < NLIST && !(LIST[g_next].rounds & (1u << (g_round - 1))))
        g_next++;
    return g_next < NLIST;
}

static void send_read(void *hl) {
    const struct adf_read *r = &LIST[g_next];
    uint32_t addr = r->addr;
    uint16_t len = r->len;
    struct hif_param sp[2] = {{&addr, 4, 0}, {&len, 2, 0}};
    g_state = WAITING;
    g_sent_ms = now_ms();
    g_reads++;
    BuildAndQueueMessage(hl, OPC_ADF0, 2u, sp, 0);
}

static void start_round(void *hl, uint32_t round) {
    g_round = round;
    g_next = 0;
    g_changed = 0;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 round %u begins\n", round);
    if (seek())
        send_read(hl);
    else
        finish(hl, "empty round");
}

static void end_round(void *hl) {
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 round %u complete, %u windows changed\n", g_round, g_changed);
    if (g_round == 1)
        g_r1_end_ms = now_ms();
    if (g_round >= ROUNDS)
        finish(hl, "all rounds complete");
    else
        g_state = PAUSE;
}

/* Raw 0xADF0 reply payload: [length u16 BE][data]. */
static void on_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_read *r;
    const uint8_t *d = p + 2;
    uint32_t len, i, diff = 0, first = 0;
    if (g_state != WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 unexpected reply 0xadf0 len=%u\n", n);
        return;
    }
    r = &LIST[g_next];
    len = n >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0;
    if (n < 2 || len != r->len || n != 2u + len) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u reply length %u (field %u), expected %u\n", g_round,
            g_next + 1, n, len, (uint32_t)r->len);
        finish(hl, "invalid reply length");
        return;
    }
    if (r->kind == K_MUST || r->kind == K_LOG) {
        for (i = 0; i < len; i++)
            if (d[i] != r->expect[i] && !diff++)
                first = i;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u address=0x%08x length=%u %s\n", g_round, g_next + 1,
            r->addr, len, diff ? "different" : "match");
        if (diff) {
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u %u byte(s) differ, first at +%u\n", g_round,
                g_next + 1, diff, first);
            dump(hl, r->addr, d, len);
            if (r->kind == K_MUST) {
                finish(hl, "image mismatch");
                return;
            }
        }
    } else if (r->kind == K_INFO) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u address=0x%08x length=%u Information\n", g_round,
            g_next + 1, r->addr, len);
        dump(hl, r->addr, d, len);
    } else {
        uint32_t slot = stable_slot(g_next);
        uint8_t *keep;
        if (slot >= NSTABLE || len != WIN) {
            finish(hl, "inconsistent window table");
            return;
        }
        keep = g_keep[slot];
        if (g_round == 1) {
            for (i = 0; i < len; i++)
                keep[i] = d[i];
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R1 #%u address=0x%08x length=%u saved\n", g_next + 1,
                r->addr, len);
            dump(hl, r->addr, d, len);
        } else {
            for (i = 0; i < len; i++)
                if (d[i] != keep[i] && !diff++)
                    first = i;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u address=0x%08x %s\n", g_round, g_next + 1, r->addr,
                diff ? "changed" : "unchanged");
            if (diff) {
                g_changed++;
                Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u %u byte(s) changed, first at +%u\n", g_round,
                    g_next + 1, diff, first);
                dump(hl, r->addr, d, len);
            }
        }
    }
    g_next++;
    if (seek())
        send_read(hl);
    else
        end_round(hl);
}

static void adf0_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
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
    /* Use the WA parameter types: 4 = u32, 2 = u16. */
    RegisterCmd(hl, OPC_ADF0, 0, GROUP_WIFI, "(4 address, 2 length)");
    UpdateCmd(hl, OPC_ADF0, 0, "WCP_ADF0_REQ", "address=%#x, length=%d", 0);
    RegisterCmd(hl, OPC_ADF0, 1, GROUP_WIFI, "(17, 13 data)");
    UpdateCmd(hl, OPC_ADF0, 1, "WCP_ADF0_CFM", "len=%d", 0);
    RegisterHandler(hl, OPC_ADF0, (void *)adf0_cb);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 registered, L2 with %u entries, rounds at 0, %u, %u s\n",
        (uint32_t)NLIST, ROUND2_S, ROUND3_S);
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
        on_reply(hl, p, payload);
    } else if (opcode == OPC_ERR && g_state == WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 R%u #%u 0xa0fe status=%u opcode=0x%04x\n", g_round, g_next + 1,
            payload >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0xffffu,
            payload >= 4 ? ((uint32_t)p[2] << 8 | p[3]) : 0u);
        finish(hl, "error reply 0xa0fe");
    } else if (opcode == OPC_AP_START && g_state == IDLE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF2 saw 0xa503\n");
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
