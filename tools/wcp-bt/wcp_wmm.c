/* Phase W: enable WMM in the P0254T wireless adapter's AP-start message.
 *
 * WlanEngine::NmeApStartReq (0x1555d0) builds message 0xA503 from the
 * network service's values. The hook at 0x155814 replaces the final EDCA
 * memcpy, then sets wmmEnabled at offset 0x73. EDCA sets start at 0x74
 * (AP's own traffic) and 0x94 (stations), four eight-byte entries each:
 * cwMin, cwMax, AIFS, padding, TXOP u16, ACM, padding. AC index order is
 * BE, BK, VI, VO. The hook destination is message + 0xAC.
 *
 * This reproduces the historical Phase W implementation, including its
 * too-strict AIFS >= 2 check on the AP's own EDCA set. In the vehicle run,
 * valid AIFS 1 values caused all eight blocks to be replaced by the station
 * defaults. See the Phase W report before using this historical variant.
 * Log lines contain EDCA data, but no SSID, credential, or device address.
 */
#include <stdint.h>
#include "profile_generated.h"

#define MSG_FROM_DST 0xacu
#define OFF_WMM 0x73u
#define OFF_EDCA 0x74u
#define EDCA_BLOCKS 8u
#define EDCA_SIZE 8u

typedef void *(*memcpy_fn)(void *, const void *, uint32_t);
typedef void (*log_fn)(void *, uint32_t, const char *, ...);
#define MEMCPY ((memcpy_fn)WA_MEMCPY)
#define LOG ((log_fn)WA_LOG)

/* Station EDCA defaults for the WMM element:
 * cwMin, cwMax, aifs, 0, txop lo, txop hi, acm, 0. */
static const uint8_t EDCA_DEFAULT[4][EDCA_SIZE] = {
    {4, 10, 3, 0, 0, 0, 0, 0},  /* BE */
    {4, 10, 7, 0, 0, 0, 0, 0},  /* BK */
    {3, 4, 2, 0, 94, 0, 0, 0},  /* VI: 94 x 32 us = 3.008 ms */
    {2, 3, 2, 0, 47, 0, 0, 0},  /* VO: 47 x 32 us = 1.504 ms */
};

static uint32_t g_calls;

static void hex(char *out, const uint8_t *p, uint32_t n) {
    static const char digits[] = "0123456789abcdef";
    uint32_t i;
    for (i = 0; i < n; i++) {
        out[2 * i] = digits[p[i] >> 4];
        out[2 * i + 1] = digits[p[i] & 15];
    }
    out[2 * n] = 0;
}

static uint32_t edca_valid(const uint8_t *e) {
    uint32_t i;
    for (i = 0; i < EDCA_BLOCKS; i++, e += EDCA_SIZE) {
        if (e[1] == 0 || e[1] > 15 || e[0] > e[1] || e[2] < 2 || e[2] > 15 || e[6] != 0)
            return 0;
    }
    return 1;
}

static void log_state(void *engine, const char *what, const uint8_t *msg) {
    char ap[4 * EDCA_SIZE * 2 + 1], bc[4 * EDCA_SIZE * 2 + 1];
    hex(ap, msg + OFF_EDCA, 4 * EDCA_SIZE);
    hex(bc, msg + OFF_EDCA + 4 * EDCA_SIZE, 4 * EDCA_SIZE);
    LOG(engine, 1, "WCP_BT: WMM %s wmm=%u phy=0x%x ap=%s bc=%s\n", what, msg[OFF_WMM], msg[0x6e], ap, bc);
}

__attribute__((used)) void *wcp_ap_edca_c(uint8_t *dst, const uint8_t *src, uint32_t n, void *engine) {
    uint8_t *msg;
    uint32_t i;
    MEMCPY(dst, src, n);
    msg = dst - MSG_FROM_DST;
    /* Act only on the expected eight-byte copy in a genuine 0xA503 message. */
    if (n != EDCA_SIZE || msg[0] != 0x03 || msg[1] != 0xa5 || msg[2] != 0 || msg[3] != 0) {
        LOG(engine, 1, "WCP_BT: WMM unexpected call n=%u, unchanged\n", n);
        return dst;
    }
    g_calls++;
    log_state(engine, "before", msg);
    msg[OFF_WMM] = 1;
    if (!edca_valid(msg + OFF_EDCA)) {
        for (i = 0; i < EDCA_BLOCKS; i++)
            MEMCPY(msg + OFF_EDCA + i * EDCA_SIZE, EDCA_DEFAULT[i & 3], EDCA_SIZE);
        LOG(engine, 1, "WCP_BT: WMM EDCA check failed, station defaults applied\n");
    }
    log_state(engine, "after", msg);
    LOG(engine, 1, "WCP_BT: WMM AP start #%u with wmmEnabled=1\n", g_calls);
    return dst;
}

/* Hook replaces BL memcpy: r0 destination, r1 source, r2 length.
 * r9 holds the WlanEngine pointer and is passed as the log object. */
__attribute__((naked, used)) void wcp_ap_edca(void) {
    __asm__ volatile("mov r3, r9\n\tb wcp_ap_edca_c\n");
}

/* The upstream linker requires waa_wa_entry for the WA role; the patcher uses
 * the wcp_ap_edca hook symbol instead. */
void waa_wa_entry(void) __attribute__((alias("wcp_ap_edca")));
