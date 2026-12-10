/* WCP-ADFW: bounded E1 write-and-restore probe for UGZZF on P0254T.
 *
 * After 0xA503, two required dispatcher reads and a saved 256-byte window
 * precede every write. Three 0xADF4 requests target one aligned word through
 * its uncached alias: pattern A, complementary pattern B, and the saved value.
 * Each write is immediately followed by a full-window 0xADF0 readback.
 * The router table and window are checked again after the writes.
 *
 * Any mismatch, bad reply, nonzero status, or observed timeout stops new
 * requests. A failure before restoration may leave a pattern in module RAM;
 * at E1, an MIB restart had not yet been proven to reset that RAM.
 * Generated image-derived expected bytes stay in a private build directory.
 * HIF declarations and registration derive from MIB STD2 WirelessBridge
 * (Copyright (c) 2026 MIB STD2 WirelessBridge contributors, MIT); see
 * third_party/mib-std2-wirelessbridge-LICENSE.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"
#include "adfw_expected.h"

#define OPC_ADF0 0xadf0u
#define OPC_ADF4 0xadf4u
#define OPC_ERR 0xa0feu
#define OPC_AP_START 0xa503u
#define GROUP_WIFI 10
#define TIMEOUT_MS 10000u
#define ROUND2_S 300u
#define WIN 256u
#define HEX_LINE 64u

#define TARGET 0x3c126000u /* start of candidate window via uncached alias */
#define PAT_A 0xc35a3ca5u  /* distinct bytes reveal byte-order errors */
#define PAT_B 0x3ca5c35au  /* complement of PAT_A toggles every bit */

/* Step type */
#define S_READ 1u
#define S_WRITE 2u
/* Read check */
#define C_IMAGE 1u /* compare with image or stop */
#define C_KEEP 2u  /* save the original window */
#define C_PAT_A 3u /* word 0 = PAT_A; rest unchanged */
#define C_PAT_B 4u /* word 0 = PAT_B; rest unchanged */
#define C_OLD 5u   /* entire window matches saved copy */
/* Write value selector */
#define V_A 1u
#define V_B 2u
#define V_OLD 3u

struct adf_step {
    uint32_t addr;
    uint16_t len; /* read length or four-byte write */
    uint8_t op;
    uint8_t check; /* read check; zero for writes */
    uint8_t value; /* write selector; zero for reads */
    uint8_t round;
    uint16_t pad;
    const uint8_t *expect;
};

/* Fixed E1 step order. */
static const struct adf_step STEPS[] = {
    {0x1c110178u, 64, S_READ, C_IMAGE, 0, 1, 0, ADFW_EXP_DISP},  /* cached dispatcher */
    {0x3c110178u, 64, S_READ, C_IMAGE, 0, 1, 0, ADFW_EXP_DISP},  /* same dispatcher via uncached alias */
    {TARGET, WIN, S_READ, C_KEEP, 0, 1, 0, 0},                   /* save window */
    {TARGET, 4, S_WRITE, 0, V_A, 1, 0, 0},
    {TARGET, WIN, S_READ, C_PAT_A, 0, 1, 0, 0},
    {TARGET, 4, S_WRITE, 0, V_B, 1, 0, 0},
    {TARGET, WIN, S_READ, C_PAT_B, 0, 1, 0, 0},
    {TARGET, 4, S_WRITE, 0, V_OLD, 1, 0, 0},                     /* restore old word */
    {TARGET, WIN, S_READ, C_OLD, 0, 1, 0, 0},
    {0x1c1243ecu, 124, S_READ, C_IMAGE, 0, 1, 0, ADFW_EXP_TAB},  /* router table unchanged */
    {TARGET, WIN, S_READ, C_OLD, 0, 2, 0, 0},                    /* second round: window still restored */
    {0x1c1243ecu, 124, S_READ, C_IMAGE, 0, 2, 0, ADFW_EXP_TAB},
};
#define NSTEPS (sizeof(STEPS) / sizeof(STEPS[0]))
_Static_assert(sizeof(ADFW_EXP_DISP) == 64 && sizeof(ADFW_EXP_TAB) == 124, "expected windows do not match");
_Static_assert((TARGET & 3u) == 0 && (TARGET >> 28) == 3u, "target must be aligned in uncached alias");

enum { IDLE, WAITING, PAUSE, DONE };

static void *g_handler;
static uint32_t g_in_rx;
static uint32_t g_state;
static uint32_t g_round;
static uint32_t g_next;   /* index into STEPS */
static uint32_t g_reqs;   /* requests sent */
static uint32_t g_writes; /* writes sent */
static uint32_t g_sent_ms;
static uint32_t g_r1_end_ms;
static uint8_t g_keep[WIN];
static uint32_t g_value; /* current write value */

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
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW finished in round %u after %u requests (%u writes): %s\n", g_round,
        g_reqs, g_writes, why);
}

static void dump(void *hl, uint32_t addr, const uint8_t *p, uint32_t len) {
    char text[2 * HEX_LINE + 1];
    uint32_t i;
    for (i = 0; i < len; i += HEX_LINE) {
        uint32_t n = len - i < HEX_LINE ? len - i : HEX_LINE;
        hex(text, p + i, n);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u 0x%08x+%03x %s\n", g_round, addr, i, text);
    }
}

static int seek(void) {
    while (g_next < NSTEPS && STEPS[g_next].round != g_round)
        g_next++;
    return g_next < NSTEPS;
}

static void send_step(void *hl) {
    const struct adf_step *s = &STEPS[g_next];
    uint32_t addr = s->addr;
    g_state = WAITING;
    g_sent_ms = now_ms();
    g_reqs++;
    if (s->op == S_WRITE) {
        struct hif_param sp[2] = {{&addr, 4, 0}, {&g_value, 4, 0}};
        g_value = s->value == V_A ? PAT_A : s->value == V_B ? PAT_B : be32(g_keep);
        g_writes++;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u write address=0x%08x value=0x%08x\n", g_round, g_next + 1,
            addr, g_value);
        BuildAndQueueMessage(hl, OPC_ADF4, 2u, sp, 0);
    } else {
        uint16_t len = s->len;
        struct hif_param sp[2] = {{&addr, 4, 0}, {&len, 2, 0}};
        BuildAndQueueMessage(hl, OPC_ADF0, 2u, sp, 0);
    }
}

static void start_round(void *hl, uint32_t round) {
    g_round = round;
    g_next = 0;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW round %u begins\n", round);
    if (seek())
        send_step(hl);
    else
        finish(hl, "empty round");
}

static void advance(void *hl) {
    g_next++;
    if (seek()) {
        send_step(hl);
        return;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW round %u complete\n", g_round);
    if (g_round == 1) {
        g_r1_end_ms = now_ms();
        g_state = PAUSE;
    } else {
        finish(hl, "all steps matched");
    }
}

/* Raw 0xADF4 reply: [status u16 BE]. */
static void on_write_reply(void *hl, const uint8_t *p, uint32_t n) {
    uint32_t st;
    if (g_state != WAITING || STEPS[g_next].op != S_WRITE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW unexpected reply 0xadf4 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf4");
        return;
    }
    if (n != 2) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u 0xadf4 reply length %u, expected 2\n", g_round, g_next + 1, n);
        finish(hl, "invalid reply length");
        return;
    }
    st = (uint32_t)p[0] << 8 | p[1];
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u 0xadf4 status=%u\n", g_round, g_next + 1, st);
    if (st != 0) {
        finish(hl, "nonzero status");
        return;
    }
    advance(hl);
}

/* Raw 0xADF0 reply: [length u16 BE][data]. */
static void on_read_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_step *s;
    const uint8_t *d = p + 2;
    uint32_t len, i, diff = 0, first = 0, word;
    if (g_state != WAITING || STEPS[g_next].op != S_READ) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW unexpected reply 0xadf0 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf0");
        return;
    }
    s = &STEPS[g_next];
    len = n >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0;
    if (n < 2 || len != s->len || n != 2u + len) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u reply length %u (field %u), expected %u\n", g_round, g_next + 1,
            n, len, (uint32_t)s->len);
        finish(hl, "invalid reply length");
        return;
    }
    if (s->check == C_KEEP) {
        if (len != WIN) {
            finish(hl, "inconsistent step list");
            return;
        }
        for (i = 0; i < len; i++)
            g_keep[i] = d[i];
        word = be32(d);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u address=0x%08x saved, word0=0x%08x\n", g_round, g_next + 1,
            s->addr, word);
        dump(hl, s->addr, d, len);
        if (word == PAT_A || word == PAT_B) {
            finish(hl, "old word equals a test pattern");
            return;
        }
        advance(hl);
        return;
    }
    if (s->check == C_IMAGE) {
        for (i = 0; i < len; i++)
            if (d[i] != s->expect[i] && !diff++)
                first = i;
    } else {
        /* Compare to the saved window with an optional replacement for word 0. */
        uint32_t want = s->check == C_PAT_A ? PAT_A : s->check == C_PAT_B ? PAT_B : be32(g_keep);
        uint8_t w[4] = {(uint8_t)(want >> 24), (uint8_t)(want >> 16), (uint8_t)(want >> 8), (uint8_t)want};
        if (len != WIN) {
            finish(hl, "inconsistent step list");
            return;
        }
        for (i = 0; i < len; i++)
            if (d[i] != (i < 4 ? w[i] : g_keep[i]) && !diff++)
                first = i;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u address=0x%08x length=%u word0=0x%08x %s\n", g_round, g_next + 1,
        s->addr, len, be32(d), diff ? "different" : "matched");
    if (diff) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u %u byte(s) differ, first at +%u\n", g_round, g_next + 1, diff,
            first);
        dump(hl, s->addr, d, len);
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
    /* Match WA parameter types: 4 = u32, 2 = u16, 17/13 = raw data. */
    RegisterCmd(hl, OPC_ADF0, 0, GROUP_WIFI, "(4 address, 2 length)");
    UpdateCmd(hl, OPC_ADF0, 0, "WCP_ADF0_REQ", "address=%#x, length=%d", 0);
    RegisterCmd(hl, OPC_ADF0, 1, GROUP_WIFI, "(17, 13 data)");
    UpdateCmd(hl, OPC_ADF0, 1, "WCP_ADF0_CFM", "len=%d", 0);
    RegisterHandler(hl, OPC_ADF0, (void *)adf_cb);
    RegisterCmd(hl, OPC_ADF4, 0, GROUP_WIFI, "(4 address, 4 value)");
    UpdateCmd(hl, OPC_ADF4, 0, "WCP_ADF4_REQ", "address=%#x, value=%#x", 0);
    RegisterCmd(hl, OPC_ADF4, 1, GROUP_WIFI, "(2 status)");
    UpdateCmd(hl, OPC_ADF4, 1, "WCP_ADF4_CFM", "status=%d", 0);
    RegisterHandler(hl, OPC_ADF4, (void *)adf_cb);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW registered, %u steps, target 0x%08x, round 2 after %u s\n",
        (uint32_t)NSTEPS, TARGET, ROUND2_S);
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
    } else if (opcode == OPC_ADF4) {
        on_write_reply(hl, p, payload);
    } else if (opcode == OPC_ERR && g_state == WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW R%u #%u 0xa0fe status=%u opcode=0x%04x\n", g_round, g_next + 1,
            payload >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0xffffu,
            payload >= 4 ? ((uint32_t)p[2] << 8 | p[3]) : 0u);
        finish(hl, "error reply 0xa0fe");
    } else if (opcode == OPC_AP_START && g_state == IDLE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFW saw 0xa503\n");
        start_round(hl, 1);
    } else if (g_state == WAITING && now_ms() - g_sent_ms > TIMEOUT_MS) {
        finish(hl, "no reply within 10 s");
    } else if (g_state == PAUSE && now_ms() - g_r1_end_ms >= ROUND2_S * 1000u) {
        start_round(hl, 2);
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
