/* Phase D: bounded, read-only UGZZF memory probe for P0254T wirelessadapter.main.
 *
 * After the first AP-start response 0xA503, send five sequential 0xADF0 reads
 * and compare them with expected windows from a user-supplied module image.
 * 0xADF0 carries [address u32][length u16] in big-endian order; its reply is
 * [length u16][data]. The module uses 0xA0FE for rejected requests.
 *
 * Safeguards: the first address is byte-palindromic; a byte-swapped length
 * of 16 becomes 4096 and would be rejected. Only one request is outstanding,
 * with no retries and at most five requests per start. A ten-second timeout
 * is evaluated when another HIF message arrives; silence sends no new read.
 * Required windows 1-4 stop the sequence on mismatch. The generated
 * adf_expected.h remains in the private build output and contains OEM bytes.
 * HIF declarations and the registration pattern derive from MIB STD2
 * WirelessBridge (Copyright (c) 2026 MIB STD2 WirelessBridge contributors,
 * MIT); see ../../third_party/mib-std2-wirelessbridge-LICENSE.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"
#include "adf_expected.h"

#define OPC_ADF0 0xadf0u
#define OPC_ERR 0xa0feu
#define OPC_AP_START 0xa503u
#define GROUP_WIFI 10
#define READS 5u
#define TIMEOUT_MS 10000u
#define WIFI_TRACE 20u
#define HEX_MAX 64u

struct adf_read {
    uint32_t addr;
    uint16_t len;
    uint16_t must_match;
    const uint8_t *expect;
};

/* Historical L1 read sequence. */
static const struct adf_read LIST[READS] = {
    {0x18010118u, 16, 1, ADF_EXP_1}, /* Flash vector window; palindromic address */
    {0x183718d8u, 64, 1, ADF_EXP_2}, /* Flash HIF group table */
    {0x1c110178u, 64, 1, ADF_EXP_3}, /* RAM dispatcher copied from Flash 0x1838f1b8 */
    {0x1c112a5cu, 32, 1, ADF_EXP_4}, /* RAM copy helper from Flash 0x18391a9c */
    {0x1c1243a4u, 64, 0, ADF_EXP_5}, /* mutable RAM command table; initial Flash 0x183a33e4 */
};
_Static_assert(sizeof(ADF_EXP_1) == 16 && sizeof(ADF_EXP_2) == 64 && sizeof(ADF_EXP_3) == 64 &&
                   sizeof(ADF_EXP_4) == 32 && sizeof(ADF_EXP_5) == 64,
               "expected windows do not match the read list");

enum { IDLE, WAITING, DONE };

static void *g_handler;
static uint32_t g_in_rx;
static uint32_t g_state;   /* IDLE until 0xA503, then WAITING or DONE */
static uint32_t g_next;    /* next read index */
static uint32_t g_sent_ms;
static uint32_t g_wifi_seen;

static void hex(char *out, const uint8_t *p, uint32_t n) {
    static const char digits[] = "0123456789abcdef";
    uint32_t i;
    for (i = 0; i < n; i++) {
        out[2 * i] = digits[p[i] >> 4];
        out[2 * i + 1] = digits[p[i] & 15];
    }
    out[2 * n] = 0;
}

/* QNX timeb with room for platform padding. */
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

static void finish(void *hl, const char *why) {
    g_state = DONE;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF finished after %u reads: %s\n", g_next, why);
}

static void send_read(void *hl) {
    const struct adf_read *r = &LIST[g_next];
    uint32_t addr = r->addr;
    uint16_t len = r->len;
    struct hif_param sp[2] = {{&addr, 4, 0}, {&len, 2, 0}};
    g_state = WAITING;
    g_sent_ms = now_ms();
    BuildAndQueueMessage(hl, OPC_ADF0, 2u, sp, 0);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF #%u sent address=0x%08x length=%u\n", g_next + 1, addr,
        (uint32_t)len);
}

/* Raw 0xADF0 reply payload: [length u16 BE][data]. */
static void on_reply(void *hl, const uint8_t *p, uint32_t n) {
    const struct adf_read *r;
    char text[2 * HEX_MAX + 1];
    uint32_t len, i, same = 1;
    if (g_state != WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF unexpected 0xadf0 reply len=%u\n", n);
        return;
    }
    r = &LIST[g_next];
    len = n >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0;
    if (n < 2 || len != r->len || n != 2u + len) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF #%u reply length %u (field %u), expected %u\n", g_next + 1,
            n, len, (uint32_t)r->len);
        g_next++;
        finish(hl, "wrong reply length");
        return;
    }
    for (i = 0; i < len; i++)
        if (p[2 + i] != r->expect[i])
            same = 0;
    hex(text, p + 2, len < HEX_MAX ? len : HEX_MAX);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF #%u address=0x%08x %s data=%s\n", g_next + 1, r->addr,
        same ? "match" : "mismatch", text);
    g_next++;
    if (!same && r->must_match)
        finish(hl, "image mismatch");
    else if (g_next >= READS)
        finish(hl, "read list complete");
    else
        send_read(hl);
}

static void adf0_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    (void)ctx;
    (void)opcode;
    (void)count;
    (void)node; /* The raw reply is checked in wcp_rx. */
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
    /* P0254 HIF type codes: 4 = u32, 2 = u16. */
    RegisterCmd(hl, OPC_ADF0, 0, GROUP_WIFI, "(4 address, 2 length)");
    UpdateCmd(hl, OPC_ADF0, 0, "WCP_ADF0_REQ", "address=%#x, length=%d", 0);
    RegisterCmd(hl, OPC_ADF0, 1, GROUP_WIFI, "(17, 13 data)");
    UpdateCmd(hl, OPC_ADF0, 1, "WCP_ADF0_CFM", "len=%d", 0);
    RegisterHandler(hl, OPC_ADF0, (void *)adf0_cb);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF registered, %u reads after 0xa503\n", READS);
}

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
    if ((opcode & 0xf000u) == 0xa000u && g_wifi_seen < WIFI_TRACE) {
        g_wifi_seen++;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF WLAN #%u op=0x%04x len=%u\n", g_wifi_seen, opcode, payload);
    }
    if (opcode == OPC_ADF0) {
        on_reply(hl, p, payload);
    } else if (opcode == OPC_ERR && g_state == WAITING) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF #%u 0xa0fe status=%u opcode=0x%04x\n", g_next + 1,
            payload >= 2 ? ((uint32_t)p[0] << 8 | p[1]) : 0xffffu,
            payload >= 4 ? ((uint32_t)p[2] << 8 | p[3]) : 0u);
        finish(hl, "0xa0fe error reply");
    } else if (opcode == OPC_AP_START && g_state == IDLE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: ADF 0xa503 seen, starting read list\n");
        send_read(hl);
    } else if (g_state == WAITING && now_ms() - g_sent_ms > TIMEOUT_MS) {
        finish(hl, "no reply within 10 s");
    }
    return result;
}

/* Freestanding helpers emitted by some clang versions. */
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
