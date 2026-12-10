/* WCP-ADFC: Stage E2 writes an IE pre-handler into unused module RAM without execution.
 * Based on the E0 memory map, E1 single-word write test, and O8 reset observation.
 * The probe reads stock dispatcher and router table bytes, records three candidate
 * RAM windows, writes 168 big-endian words through the uncached alias, reads them
 * back, and repeats the read after 300 seconds. It never redirects the router
 * table entry at 0x1c1243f0. Unexpected replies stop all further requests.
 * Build-generated expectations and code stay in the private artifact directory.
 * HIF declarations and registration derive from MIB STD2 WirelessBridge
 * (Copyright (c) 2026 MIB STD2 WirelessBridge contributors, MIT); see
 * third_party/mib-std2-wirelessbridge-LICENSE.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"
#include "adfc_expected.h"

#define OPC_ADF0 0xadf0u
#define OPC_ADF4 0xadf4u
#define OPC_ERR 0xa0feu
#define OPC_AP_START 0xa503u
#define GROUP_WIFI 10
#define TIMEOUT_MS 10000u
#define ROUND2_S 300u
#define WIN 256u
#define NWIN 3u
#define AREA (NWIN * WIN)
#define HEX_LINE 64u
#define LOG_EVERY 32u /* progress every 32 words */

#define TARGET 0x3c126000u /* start of code area through uncached alias */
#define CODE_WORDS (ADFC_CODE_LEN / 4u)

#define S_READ 1u
#define S_CODE 2u
#define C_IMAGE 1u  /* match image or stop */
#define C_BEFORE 2u /* save baseline */
#define C_CODE 3u   /* code matches, trailing bytes unchanged */

struct adf_step {
    uint32_t addr;
    uint16_t len; /* read length; code length */
    uint8_t op;
    uint8_t check;
    uint8_t round;
    uint8_t pad8;
    uint16_t pad;
    const uint8_t *expect;
};

/* Order from Stage E2 test plan. */
static const struct adf_step STEPS[] = {
    {0x1c110178u, 64, S_READ, C_IMAGE, 1, 0, 0, ADFC_EXP_DISP},  /* cached dispatcher */
    {0x3c110178u, 64, S_READ, C_IMAGE, 1, 0, 0, ADFC_EXP_DISP},  /* same through uncached alias */
    {0x1c1243ecu, 124, S_READ, C_IMAGE, 1, 0, 0, ADFC_EXP_TAB},  /* stock jump table */
    {TARGET, WIN, S_READ, C_BEFORE, 1, 0, 0, 0},
    {TARGET + WIN, WIN, S_READ, C_BEFORE, 1, 0, 0, 0},
    {TARGET + 2 * WIN, WIN, S_READ, C_BEFORE, 1, 0, 0, 0},
    {TARGET, ADFC_CODE_LEN, S_CODE, 0, 1, 0, 0, ADFC_CODE},       /* write code */
    {TARGET, WIN, S_READ, C_CODE, 1, 0, 0, 0},
    {TARGET + WIN, WIN, S_READ, C_CODE, 1, 0, 0, 0},
    {TARGET + 2 * WIN, WIN, S_READ, C_CODE, 1, 0, 0, 0},
    {0x1c1243ecu, 124, S_READ, C_IMAGE, 1, 0, 0, ADFC_EXP_TAB},  /* jump table unchanged */
    {TARGET, WIN, S_READ, C_CODE, 2, 0, 0, 0},                   /* round 2 */
    {TARGET + WIN, WIN, S_READ, C_CODE, 2, 0, 0, 0},
    {TARGET + 2 * WIN, WIN, S_READ, C_CODE, 2, 0, 0, 0},
    {0x1c1243ecu, 124, S_READ, C_IMAGE, 2, 0, 0, ADFC_EXP_TAB},
};
#define NSTEPS (sizeof(STEPS) / sizeof(STEPS[0]))
_Static_assert(sizeof(ADFC_EXP_DISP) == 64 && sizeof(ADFC_EXP_TAB) == 124, "expectations have wrong size");
_Static_assert(sizeof(ADFC_CODE) == ADFC_CODE_LEN, "code length mismatch");
_Static_assert(ADFC_CODE_LEN % 4u == 0 && ADFC_CODE_LEN > 2u * WIN && ADFC_CODE_LEN <= AREA,
               "code must fit three windows and whole words");
_Static_assert((TARGET & 3u) == 0 && (TARGET >> 28) == 3u && TARGET + AREA <= 0x3c127000u,
               "target must be aligned inside uncached code window");

enum { IDLE, WAITING, PAUSE, DONE };

static void *g_handler;
static uint32_t g_in_rx;
static uint32_t g_state;
static uint32_t g_round;
static uint32_t g_next;   /* Index in STEPS */
static uint32_t g_word;   /* next code word in S_CODE step */
static uint32_t g_reqs;   /* sent requests */
static uint32_t g_writes; /* sent write commands */
static uint32_t g_sent_ms;
static uint32_t g_r1_end_ms;
static uint8_t g_before[AREA];
static uint32_t g_value; /* current write value */
static uint32_t g_addr;  /* current request address */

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
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC finished in round %u after %u requests (%u write commands): %s\n", g_round,
        g_reqs, g_writes, why);
}

static void dump(void *hl, uint32_t addr, const uint8_t *p, uint32_t len) {
    char text[2 * HEX_LINE + 1];
    uint32_t i;
    for (i = 0; i < len; i += HEX_LINE) {
        uint32_t n = len - i < HEX_LINE ? len - i : HEX_LINE;
        hex(text, p + i, n);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u 0x%08x+%03x %s\n", g_round, addr, i, text);
    }
}

static int seek(void) {
    while (g_next < NSTEPS && STEPS[g_next].round != g_round)
        g_next++;
    return g_next < NSTEPS;
}

static void send_read(void *hl, uint32_t addr, uint16_t len) {
    struct hif_param sp[2] = {{&g_addr, 4, 0}, {&len, 2, 0}};
    g_addr = addr;
    BuildAndQueueMessage(hl, OPC_ADF0, 2u, sp, 0);
}

static void send_word(void *hl) {
    struct hif_param sp[2] = {{&g_addr, 4, 0}, {&g_value, 4, 0}};
    g_addr = TARGET + 4u * g_word;
    g_value = be32(ADFC_CODE + 4u * g_word);
    g_writes++;
    if (g_word == 0 || g_word + 1u == CODE_WORDS)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u write word %u address=0x%08x value=0x%08x\n", g_round,
            g_next + 1, g_word, g_addr, g_value);
    BuildAndQueueMessage(hl, OPC_ADF4, 2u, sp, 0);
}

static void send_step(void *hl) {
    const struct adf_step *s = &STEPS[g_next];
    g_state = WAITING;
    g_sent_ms = now_ms();
    g_reqs++;
    if (s->op == S_CODE)
        send_word(hl);
    else
        send_read(hl, s->addr, s->len);
}

static void start_round(void *hl, uint32_t round) {
    g_round = round;
    g_next = 0;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC round %u begins\n", round);
    if (seek())
        send_step(hl);
    else
        finish(hl, "empty round");
}

static void advance(void *hl) {
    g_next++;
    g_word = 0;
    if (seek()) {
        send_step(hl);
        return;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC round %u complete\n", g_round);
    if (g_round == 1) {
        g_r1_end_ms = now_ms();
        g_state = PAUSE;
    } else {
        finish(hl, "all steps as expected");
    }
}

/* 0xADF4 reply raw payload: [status u16 BE]. */
static void on_write_reply(void *hl, const uint8_t *p, uint32_t n) {
    uint32_t st;
    if (g_state != WAITING || STEPS[g_next].op != S_CODE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC unexpected reply 0xadf4 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf4");
        return;
    }
    if (n != 2) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u word %u reply length 0xadf4 %u, expected 2\n", g_round,
            g_next + 1, g_word, n);
        finish(hl, "invalid reply length");
        return;
    }
    st = (uint32_t)p[0] << 8 | p[1];
    if (st != 0) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u wort %u 0xadf4 status=%u\n", g_round, g_next + 1, g_word, st);
        finish(hl, "nonzero status");
        return;
    }
    g_word++;
    if (g_word % LOG_EVERY == 0 || g_word == CODE_WORDS)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u %u of %u words written, Status 0\n", g_round, g_next + 1,
            g_word, (uint32_t)CODE_WORDS);
    if (g_word < CODE_WORDS) {
        g_sent_ms = now_ms();
        g_reqs++;
        send_word(hl);
        return;
    }
    advance(hl);
}

/* 0xADF0 reply raw payload: [length u16 BE][data]. */
static void on_read_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_step *s;
    const uint8_t *d = p + 2;
    uint32_t len, i, off, diff = 0, first = 0, code = 0;
    if (g_state != WAITING || STEPS[g_next].op != S_READ) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC unexpected reply 0xadf0 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf0");
        return;
    }
    s = &STEPS[g_next];
    len = n >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0;
    if (n < 2 || len != s->len || n != 2u + len) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u reply length %u (field %u), expected %u\n", g_round, g_next + 1,
            n, len, (uint32_t)s->len);
        finish(hl, "invalid reply length");
        return;
    }
    if (s->check == C_BEFORE || s->check == C_CODE) {
        off = s->addr - TARGET;
        if (len != WIN || s->addr < TARGET || off + WIN > AREA) {
            finish(hl, "inconsistent step list");
            return;
        }
        if (s->check == C_BEFORE) {
            for (i = 0; i < len; i++) {
                g_before[off + i] = d[i];
                code += off + i < ADFC_CODE_LEN && d[i] == ADFC_CODE[off + i];
            }
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u address=0x%08x saved, %u bytes already match code\n", g_round,
                g_next + 1, s->addr, code);
            dump(hl, s->addr, d, len);
            advance(hl);
            return;
        }
        for (i = 0; i < len; i++) {
            uint8_t want = off + i < ADFC_CODE_LEN ? ADFC_CODE[off + i] : g_before[off + i];
            if (d[i] != want && !diff++)
                first = i;
        }
    } else {
        for (i = 0; i < len; i++)
            if (d[i] != s->expect[i] && !diff++)
                first = i;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u address=0x%08x length=%u %s\n", g_round, g_next + 1, s->addr, len,
        diff ? "different" : (s->check == C_CODE ? "code matches, trailing bytes unchanged" : "as expected"));
    if (diff) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u %u bytes differ, first at +%u\n", g_round, g_next + 1, diff,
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
    (void)node; /* Raw reply processing in wcp_rx, independent of schema parsing. */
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
    /* Type codes as used by stock WA: 4 = u32, 2 = u16, "17, 13 data" = raw data. */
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
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC registered, %u steps, code %u bytes at 0x%08x, round 2 after %u s\n",
        (uint32_t)NSTEPS, (uint32_t)ADFC_CODE_LEN, TARGET, ROUND2_S);
}

#ifndef WCP_HOSTTEST /* Host test calls wcp_register_entry directly. */
/* Constructor detour: r0 = HifHandler; call stock registration first. */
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

/* ParseMessage detour with the stock signature (Analyse 5.7). */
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
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC R%u #%u wort %u 0xa0fe status=%u opcode=0x%04x\n", g_round, g_next + 1,
            g_word, payload >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0xffffu,
            payload >= 4 ? ((uint32_t)p[2] << 8 | p[3]) : 0u);
        finish(hl, "error reply 0xa0fe");
    } else if (opcode == OPC_AP_START && g_state == IDLE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFC 0xa503 observed\n");
        start_round(hl, 1);
    } else if (g_state == WAITING && now_ms() - g_sent_ms > TIMEOUT_MS) {
        finish(hl, "no reply within 10 s");
    } else if (g_state == PAUSE && now_ms() - g_r1_end_ms >= ROUND2_S * 1000u) {
        start_round(hl, 2);
    }
    return result;
}

#ifndef WCP_HOSTTEST
/* Helpers expected by clang for structure initialization. */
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
