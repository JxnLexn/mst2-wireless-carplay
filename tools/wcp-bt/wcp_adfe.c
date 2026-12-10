/* Phase E3: one-boot volatile Apple IE entry probe for P0254T.
 * First verify and write the 672-byte pre-handler into candidate module RAM.
 * Only when that completes before AP start, atomically redirect the HipReq
 * router table entry. Check the table, code, and counters at scheduled times.
 * A detected live mismatch attempts a one-word restoration of the stock entry.
 * HIF declarations and registration derive from MIB STD2 WirelessBridge
 * (Copyright (c) 2026 MIB STD2 WirelessBridge contributors, MIT); see
 * third_party/mib-std2-wirelessbridge-LICENSE.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"
#include "adfe_expected.h"

#define OPC_ADF0 0xadf0u
#define OPC_ADF4 0xadf4u
#define OPC_ERR 0xa0feu
#define OPC_AP_START 0xa503u
#define GROUP_WIFI 10
#define TIMEOUT_MS 10000u
#define AP_TIMEOUT_MS 60000u
#define WIN 256u
#define NWIN 3u
#define AREA (NWIN * WIN)
#define HEX_LINE 64u
#define LOG_EVERY 32u

#define TARGET 0x3c126000u
#define TABLE 0x1c1243ecu
#define ENTRY 0x1c1243f0u
#define ENTRY_ORIG 0x1c11d3d8u
#define ENTRY_NEW TARGET
#define CODE_WORDS (ADFE_CODE_LEN / 4u)
#define NCNT ADFE_CNT_N
#define AP_MSG_FROM_DST 0xacu
#define AP_COPY_LEN 8u

#define S_READ 1u
#define S_CODE 2u
#define S_WORD 3u
#define C_IMAGE 1u
#define C_BEFORE 2u
#define C_CODE 3u
#define C_ENTRY 4u
#define C_LIVE 5u
#define R_PREP 1u
#define R_ENTRY 2u
#define R_LIVE 3u
#define R_BACK 4u

struct adf_step {
    uint32_t addr;
    uint16_t len;
    uint8_t op;
    uint8_t check;
    uint8_t round;
    uint8_t pad8;
    uint16_t pad;
    const uint8_t *expect;
    uint32_t value;
};


static const struct adf_step STEPS[] = {
    {0x1c110178u, 64, S_READ, C_IMAGE, R_PREP, 0, 0, ADFE_EXP_DISP, 0},
    {0x3c110178u, 64, S_READ, C_IMAGE, R_PREP, 0, 0, ADFE_EXP_DISP, 0},
    {TABLE, 124, S_READ, C_IMAGE, R_PREP, 0, 0, ADFE_EXP_TAB, 0},
    {TARGET, WIN, S_READ, C_BEFORE, R_PREP, 0, 0, 0, 0},
    {TARGET + WIN, WIN, S_READ, C_BEFORE, R_PREP, 0, 0, 0, 0},
    {TARGET + 2 * WIN, WIN, S_READ, C_BEFORE, R_PREP, 0, 0, 0, 0},
    {TARGET, ADFE_CODE_LEN, S_CODE, 0, R_PREP, 0, 0, ADFE_CODE, 0},
    {TARGET, WIN, S_READ, C_CODE, R_PREP, 0, 0, 0, 0},
    {TARGET + WIN, WIN, S_READ, C_CODE, R_PREP, 0, 0, 0, 0},
    {TARGET + 2 * WIN, WIN, S_READ, C_CODE, R_PREP, 0, 0, 0, 0},
    {TABLE, 124, S_READ, C_IMAGE, R_PREP, 0, 0, ADFE_EXP_TAB, 0},
    {ENTRY, 4, S_WORD, 0, R_ENTRY, 0, 0, 0, ENTRY_NEW},
    {TABLE, 124, S_READ, C_ENTRY, R_LIVE, 0, 0, ADFE_EXP_TAB, 0},
    {TARGET, WIN, S_READ, C_LIVE, R_LIVE, 0, 0, 0, 0},
    {TARGET + WIN, WIN, S_READ, C_LIVE, R_LIVE, 0, 0, 0, 0},
    {TARGET + 2 * WIN, WIN, S_READ, C_LIVE, R_LIVE, 0, 0, 0, 0},
    {ENTRY, 4, S_WORD, 0, R_BACK, 0, 0, 0, ENTRY_ORIG},
    {TABLE, 124, S_READ, C_IMAGE, R_BACK, 0, 0, ADFE_EXP_TAB, 0},
};
#define NSTEPS (sizeof(STEPS) / sizeof(STEPS[0]))
#define STEP_ENTRY 11u

static const uint16_t LIVE_S[] = {0, 60, 300, 900, 1800, 3600};
#define NLIVE (sizeof(LIVE_S) / sizeof(LIVE_S[0]))

_Static_assert(sizeof(ADFE_EXP_DISP) == 64 && sizeof(ADFE_EXP_TAB) == 124, "expectation sizes differ");
_Static_assert(sizeof(ADFE_CODE) == ADFE_CODE_LEN, "code length differs");
_Static_assert(ADFE_CODE_LEN % 4u == 0 && ADFE_CODE_LEN > 2u * WIN && ADFE_CODE_LEN <= AREA,
               "code must fit three windows and whole words");
_Static_assert((TARGET & 3u) == 0 && (TARGET >> 28) == 3u && TARGET + AREA <= 0x3c127000u,
               "target must be aligned inside uncached code window");
_Static_assert(ENTRY == TABLE + 4u && (ENTRY >> 28) == 1u && (ENTRY_NEW >> 28) == 3u,
               "entry is cached in table, target is uncached");
_Static_assert(ADFE_CNT_OFF % 4u == 0 && ADFE_CNT_OFF + 4u * NCNT <= ADFE_CODE_LEN && NCNT == 6u &&
                   ADFE_CNT_OFF / WIN == (ADFE_CNT_OFF + 4u * NCNT - 1u) / WIN,
               "counters must fit in one code window");

enum { IDLE, WAITING, READY, BUSY, APWAIT, PAUSE, DONE };

static void *g_handler;
static uint32_t g_in_rx;
static volatile uint32_t g_state;
static volatile uint32_t g_ap_req;
static volatile uint32_t g_ap_calls;
static uint32_t g_ap_seen;
static uint32_t g_round;
static uint32_t g_next;
static uint32_t g_word;
static uint32_t g_reqs;
static uint32_t g_writes;
static uint32_t g_pass;
static uint32_t g_sent_ms;
static uint32_t g_ap_ms;
static uint32_t g_entry;
static const char *const ENTRY_TEXT[5] = {"never sent", "sent without confirmation", "set",
                                          "restore without confirmation", "restored"};
static uint32_t g_cnt[NCNT];
static uint8_t g_before[AREA];
static uint32_t g_value;
static uint32_t g_addr;

static const char *const CNT_NAMES[NCNT] = {"calls", "0318", "extended", "already_has_ie", "allocation_failed",
                                            "rejected"};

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
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE finished in round %u after %u requests (%u write commands, entry %s): %s\n",
        g_round, g_reqs, g_writes, ENTRY_TEXT[g_entry], why);
}

static void dump(void *hl, uint32_t addr, const uint8_t *p, uint32_t len) {
    char text[2 * HEX_LINE + 1];
    uint32_t i;
    for (i = 0; i < len; i += HEX_LINE) {
        uint32_t n = len - i < HEX_LINE ? len - i : HEX_LINE;
        hex(text, p + i, n);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u 0x%08x+%03x %s\n", g_round, addr, i, text);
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

static void send_write(void *hl, uint32_t addr, uint32_t value) {
    struct hif_param sp[2] = {{&g_addr, 4, 0}, {&g_value, 4, 0}};
    g_addr = addr;
    g_value = value;
    g_writes++;
    BuildAndQueueMessage(hl, OPC_ADF4, 2u, sp, 0);
}

static void send_word(void *hl) {
    uint32_t addr = TARGET + 4u * g_word, value = be32(ADFE_CODE + 4u * g_word);
    if (g_word == 0 || g_word + 1u == CODE_WORDS)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u write word %u address=0x%08x value=0x%08x\n", g_round,
            g_next + 1, g_word, addr, value);
    send_write(hl, addr, value);
}


static void send_step(void *hl) {
    const struct adf_step *s = &STEPS[g_next];
    g_sent_ms = now_ms();
    g_reqs++;
    g_state = WAITING;
    __sync_synchronize();
    if (s->op == S_CODE) {
        send_word(hl);
    } else if (s->op == S_WORD) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u write entry address=0x%08x value=0x%08x\n", g_round,
            g_next + 1, s->addr, s->value);
        g_entry = g_round == R_ENTRY ? 1u : 3u;
        send_write(hl, s->addr, s->value);
    } else {
        send_read(hl, s->addr, s->len);
    }
}

static void start_round(void *hl, uint32_t round) {
    g_round = round;
    g_next = 0;
    g_word = 0;
    if (round == R_LIVE)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE round 3 check %u of %u (%u s after 0xa503)\n", g_pass + 1,
            (uint32_t)NLIVE, (uint32_t)LIVE_S[g_pass]);
    else
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE round %u begins\n", round);
    if (seek())
        send_step(hl);
    else
        finish(hl, "empty round");
}

static void start_live(void *hl) {
    g_ap_ms = now_ms();
    g_pass = 0;
    start_round(hl, R_LIVE);
}

static void advance(void *hl) {
    g_next++;
    g_word = 0;
    if (seek()) {
        send_step(hl);
        return;
    }
    if (g_round == R_PREP) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE round 1 complete, ready for entry at AP start\n");
        __sync_synchronize();
        g_state = READY;
        __sync_synchronize();

        if (g_ap_req && __sync_bool_compare_and_swap(&g_state, READY, DONE))
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE finished in round 1 after %u requests (%u write commands, entry never "
                                   "sent): AP start before preparation completed\n", g_reqs, g_writes);
        return;
    }
    if (g_round == R_LIVE) {
        g_pass++;
        if (g_pass < NLIVE) {
            g_state = PAUSE;
            return;
        }
        finish(hl, "all checks as expected, entry remains until reboot");
        return;
    }
    if (g_round == R_BACK) {
        finish(hl, "restore completed, entry is stock again");
        return;
    }
    finish(hl, "inconsistent step list");
}


static void deviation(void *hl) {
    if (g_round == R_LIVE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE mismatch in round 3, restoring: entry to 0x%08x\n", ENTRY_ORIG);
        start_round(hl, R_BACK);
        return;
    }
    finish(hl, g_round == R_BACK ? "restore: jump table differs" : "mismatch");
}


static void on_write_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_step *s;
    uint32_t st;
    if (g_state != WAITING || (STEPS[g_next].op != S_CODE && STEPS[g_next].op != S_WORD)) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE unexpected reply 0xadf4 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf4");
        return;
    }
    s = &STEPS[g_next];
    if (n != 2) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u word %u reply length 0xadf4 %u, expected 2\n", g_round,
            g_next + 1, g_word, n);
        finish(hl, "invalid reply length");
        return;
    }
    st = (uint32_t)p[0] << 8 | p[1];
    if (st != 0) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u word %u 0xadf4 status=%u\n", g_round, g_next + 1, g_word, st);
        finish(hl, "nonzero status");
        return;
    }
    if (s->op == S_WORD) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u entry 0x%08x := 0x%08x, status 0\n", g_round, g_next + 1,
            s->addr, s->value);
        g_entry = g_round == R_ENTRY ? 2u : 4u;
        if (g_round == R_ENTRY) {
            g_state = APWAIT;
            if (g_ap_seen)
                start_live(hl);
            return;
        }
        advance(hl);
        return;
    }
    g_word++;
    if (g_word % LOG_EVERY == 0 || g_word == CODE_WORDS)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u %u of %u words written, status 0\n", g_round, g_next + 1,
            g_word, (uint32_t)CODE_WORDS);
    if (g_word < CODE_WORDS) {
        g_sent_ms = now_ms();
        g_reqs++;
        send_word(hl);
        return;
    }
    advance(hl);
}


static int counters_ok(void *hl, const uint8_t *c) {
    uint32_t v[NCNT], i, ok = 1;
    for (i = 0; i < NCNT; i++) {
        v[i] = be32(c + 4u * i);
        ok &= v[i] >= g_cnt[i];
    }
    ok &= v[1] <= v[0];
    ok &= (uint64_t)v[2] + v[3] + v[4] + v[5] <= 2ull * v[1];
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u K%u counters %s=%u %s=%u %s=%u %s=%u %s=%u %s=%u%s\n", g_round,
        g_pass + 1, CNT_NAMES[0], v[0], CNT_NAMES[1], v[1], CNT_NAMES[2], v[2], CNT_NAMES[3], v[3], CNT_NAMES[4],
        v[4], CNT_NAMES[5], v[5], ok ? "" : " inconsistent");
    if (ok)
        for (i = 0; i < NCNT; i++)
            g_cnt[i] = v[i];
    return ok;
}


static void on_read_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_step *s;
    const uint8_t *d = p + 2;
    uint32_t len, i, off, diff = 0, first = 0, code = 0, cnt_bad = 0;
    if (g_state != WAITING || STEPS[g_next].op != S_READ) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE unexpected reply 0xadf0 len=%u\n", n);
        finish(hl, "unexpected reply 0xadf0");
        return;
    }
    s = &STEPS[g_next];
    len = n >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0;
    if (n < 2 || len != s->len || n != 2u + len) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u reply length %u (field %u), expected %u\n", g_round, g_next + 1,
            n, len, (uint32_t)s->len);
        finish(hl, "invalid reply length");
        return;
    }
    if (s->check == C_BEFORE || s->check == C_CODE || s->check == C_LIVE) {
        off = s->addr - TARGET;
        if (len != WIN || s->addr < TARGET || off + WIN > AREA) {
            finish(hl, "inconsistent step list");
            return;
        }
        if (s->check == C_BEFORE) {
            for (i = 0; i < len; i++) {
                g_before[off + i] = d[i];
                code += off + i < ADFE_CODE_LEN && d[i] == ADFE_CODE[off + i];
            }
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u address=0x%08x saved, %u bytes already match code\n", g_round,
                g_next + 1, s->addr, code);
            dump(hl, s->addr, d, len);
            advance(hl);
            return;
        }
        for (i = 0; i < len; i++) {
            uint32_t o = off + i;
            uint8_t want = o < ADFE_CODE_LEN ? ADFE_CODE[o] : g_before[o];
            if (s->check == C_LIVE && o >= ADFE_CNT_OFF && o < ADFE_CNT_OFF + 4u * NCNT)
                continue;
            if (d[i] != want && !diff++)
                first = i;
        }
        if (s->check == C_LIVE && ADFE_CNT_OFF >= off && ADFE_CNT_OFF < off + WIN)
            cnt_bad = !counters_ok(hl, d + (ADFE_CNT_OFF - off));
    } else {
        for (i = 0; i < len; i++) {
            uint8_t want = s->expect[i];
            if (s->check == C_ENTRY && s->addr + i >= ENTRY && s->addr + i < ENTRY + 4u)
                want = (uint8_t)(ENTRY_NEW >> (8u * (3u - (s->addr + i - ENTRY))));
            if (d[i] != want && !diff++)
                first = i;
        }
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u address=0x%08x length=%u %s\n", g_round, g_next + 1, s->addr, len,
        diff ? "different"
             : (s->check == C_CODE   ? "code matches, trailing bytes unchanged"
                : s->check == C_LIVE ? "code matches except counters, trailing bytes unchanged"
                : s->check == C_ENTRY ? "as expected, entry points to code"
                                      : "as expected"));
    if (diff || cnt_bad) {
        if (diff)
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u %u bytes differ, first at +%u\n", g_round, g_next + 1,
                diff, first);
        dump(hl, s->addr, d, len);
        deviation(hl);
        return;
    }
    advance(hl);
}


static void on_ap_reply(void *hl) {
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE 0xa503 observed, state %u\n", (uint32_t)g_state);
    if (g_state == APWAIT)
        start_live(hl);
    else if (g_state == WAITING && g_round == R_ENTRY)
        g_ap_seen = 1;
}

static void adf_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    (void)ctx;
    (void)opcode;
    (void)count;
    (void)node;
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
    if (be32(ADFE_EXP_TAB + (ENTRY - TABLE)) != ENTRY_ORIG) {
        g_state = DONE;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE image entry is not 0x%08x, probe disabled\n", ENTRY_ORIG);
    } else {
        Log(hl, WAA_LOG_LEVEL,
            "WCP_BT: ADFE registered, %u steps, code %u bytes at 0x%08x, entry 0x%08x := 0x%08x at AP start, "
            "counters at +0x%x\n",
            (uint32_t)NSTEPS, (uint32_t)ADFE_CODE_LEN, TARGET, ENTRY, ENTRY_NEW, (uint32_t)ADFE_CNT_OFF);
    }
    __sync_synchronize();
    g_handler = handler;
}

#ifndef WCP_HOSTTEST

__attribute__((naked)) void waa_wa_entry(void) {
    __asm__ volatile("push {r0-r3,r12,lr}\n"
                     "ldr r12,=" WAA_STRING(WA_REGISTER_CALLBACKS) "\n"
                     "blx r12\n"
                     "ldr r0,[sp]\n"
                     "bl wcp_register_entry\n"
                     "pop {r0-r3,r12,lr}\n"
                     "bx lr\n");
}
typedef void *(*memcpy_fn)(void *, const void *, uint32_t);
#define AP_MEMCPY ((memcpy_fn)WA_MEMCPY)
#else
#define AP_MEMCPY test_memcpy
#endif
void wcp_register_entry(void *handler) { wcp_register(handler); }


void *wcp_ap_hook(uint8_t *dst, const uint8_t *src, uint32_t n) {
    const uint8_t *msg;
    void *handler, *hl;
    uint32_t calls;
    AP_MEMCPY(dst, src, n);
    handler = g_handler;
    if (!handler)
        return dst;
    hl = HL_OF(handler);
    msg = dst - AP_MSG_FROM_DST;
    if (n != AP_COPY_LEN || msg[0] != 0x03 || msg[1] != 0xa5 || msg[2] != 0 || msg[3] != 0) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE hook: unexpected call n=%u, no action\n", n);
        return dst;
    }
    calls = ++g_ap_calls;
    g_ap_req = 1;
    __sync_synchronize();
    if (!__sync_bool_compare_and_swap(&g_state, READY, BUSY)) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE AP start #%u, state %u: no entry\n", calls, (uint32_t)g_state);
        return dst;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE AP start #%u: queue entry before 0xa503\n", calls);
    g_round = R_ENTRY;
    g_next = STEP_ENTRY;
    g_word = 0;
    send_step(hl);
    return dst;
}


typedef uint16_t *(*parse_fn)(uint16_t *, void *, const uint8_t *, uint32_t, uint32_t);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag) {
    uint32_t offset = 0, opcode = 0, payload = 0, state;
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
    state = g_state;
    if (!top || !opcode || state == DONE || state == READY || state == BUSY)
        return result;
    p = buf + offset + 4u;
    if (opcode == OPC_ADF0) {
        on_read_reply(hl, p, payload);
    } else if (opcode == OPC_ADF4) {
        on_write_reply(hl, p, payload);
    } else if (opcode == OPC_ERR && state == WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE R%u #%u word %u 0xa0fe status=%u opcode=0x%04x\n", g_round, g_next + 1,
            g_word, payload >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0xffffu,
            payload >= 4 ? ((uint32_t)p[2] << 8 | p[3]) : 0u);
        finish(hl, "error reply 0xa0fe");
    } else if (opcode == OPC_AP_START) {
        on_ap_reply(hl);
    } else if (state == IDLE) {
        if (g_ap_req) {
            finish(hl, "AP start before preparation began");
        } else {
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE first HIF message 0x%04x, preparation begins\n", opcode);
            start_round(hl, R_PREP);
        }
    } else if (state == WAITING && now_ms() - g_sent_ms > TIMEOUT_MS) {
        finish(hl, "no reply within 10 s");
    } else if (state == APWAIT && now_ms() - g_sent_ms > AP_TIMEOUT_MS) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADFE no 0xa503 reply within 60 s after entry; checking begins\n");
        start_live(hl);
    } else if (state == PAUSE && now_ms() - g_ap_ms >= LIVE_S[g_pass] * 1000u) {
        start_round(hl, R_LIVE);
    }
    return result;
}

#ifndef WCP_HOSTTEST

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
