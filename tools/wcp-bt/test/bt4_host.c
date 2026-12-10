/* Host simulation for Phase V4 outgoing SPP. HIF lifecycle messages and
 * ConnectDevice/DisconnectDevice calls are synthetic; no vehicle is accessed.
 */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hif.h"

void wcp_register_entry(void *handler);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag);
void wcp_connect(void *dm, uint32_t r1, uint64_t bdaddr, uint32_t function, uint32_t instance);
void wcp_disconnect(void *dm, uint32_t function, uint32_t instance);

typedef void (*cb_fn)(void *, uint32_t, uint32_t, const void *);
static uint64_t clock_ms = 1000000;
static uint8_t hl_mem[64];
static void *handler[1] = {hl_mem};
static int dm_obj;
static cb_fn handlers[16];
static uint32_t handler_op[16], nhandlers;
static const char *scenario;
static const uint8_t A[6] = {0x11, 0x22, 0x33, 0x44, 0x55, 0x66};
#ifndef WCP_V5
#define WCP_V5 0
#endif
#ifndef WCP_V6
#define WCP_V6 0
#endif
#define A_BE 0x112233445566ull
#define A_LE 0x665544332211ull
#define B_BE 0x112233445567ull

static int is(const char *s) { return !strcmp(scenario, s); }

void test_register_cmd(void *hl, uint32_t opcode, int kind, int group, const char *schema) {}
void test_update_cmd(void *hl, uint32_t opcode, int kind, const char *name, const char *fmt, int ms) {}
void test_register_handler(void *hl, uint32_t opcode, void *func) {
    if (nhandlers < 16) {
        handler_op[nhandlers] = opcode;
        handlers[nhandlers++] = (cb_fn)func;
    }
}
void test_log(void *obj, int level, const char *fmt, ...) {
    va_list ap;
    if (obj != hl_mem)
        printf("TEST FAIL log used wrong object\n");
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
static int in_receive_callback;
uint16_t *test_parse(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag) {
#if WCP_V6
    if (len >= 7 && buf[0] == 0x00 && buf[1] == 0x63) {
        uint32_t n = (uint32_t)buf[5] | ((uint32_t)buf[6] << 8);
        struct test_pnode node[3] = {{buf + 4, 1}, {buf + 5, 2}, {buf + 7, (uint16_t)n}};
        if (len != n + 7)
            printf("TEST FAIL malformed simulated RX\n");
        for (uint32_t i = 0; i < nhandlers; i++)
            if (handler_op[i] == 0x6300) {
                in_receive_callback = 1;
                handlers[i](handler, 0x6300, 3, node);
                in_receive_callback = 0;
            }
    }
#endif
    return out;
}
void test_queue(void *hl, uint32_t code, uint32_t count, const void *params, char flag) {
    const struct hif_param *p = params;
    uint32_t i;
    if (hl != hl_mem)
        printf("TEST FAIL send used wrong HIF object\n");
    if (in_receive_callback)
        printf("TEST FAIL send inside receive callback\n");
    printf("EV tx op=0x%04x count=%u", code, count);
    if (count == 3) {
        printf(" inst=%u len=%u data=", *(const uint8_t *)p[0].ptr, *(const uint16_t *)p[1].ptr);
        for (i = 0; i < p[2].size; i++)
            printf("%02x", ((const uint8_t *)p[2].ptr)[i]);
    }
    printf("\n");
}
void test_connect(void *dm, uint32_t r1, uint64_t bdaddr, uint32_t function, uint32_t instance) {
    if (dm != &dm_obj)
        printf("TEST FAIL ConnectDevice used wrong object\n");
    printf("EV connect r1=0x%x fn=0x%x inst=%u addr=%012llx\n", r1, function, instance,
           (unsigned long long)bdaddr);
}
void test_disconnect(void *dm, uint32_t function, uint32_t instance) {
    if (dm != &dm_obj)
        printf("TEST FAIL DisconnectDevice used wrong object\n");
    printf("EV disconnect fn=0x%x inst=%u\n", function, instance);
}

static void msg(uint32_t opcode, const uint8_t *payload, uint32_t n) {
    uint8_t buf[64];
    uint16_t out[8];
    buf[0] = (uint8_t)opcode, buf[1] = (uint8_t)(opcode >> 8), buf[2] = (uint8_t)n, buf[3] = (uint8_t)(n >> 8);
    memcpy(buf + 4, payload, n);
    wcp_rx(out, hl_mem, buf, 4 + n, 0);
}
static void connected(const uint8_t *addr, uint8_t status, uint32_t fn, uint8_t inst) {
    uint8_t p[12] = {status};
    memcpy(p + 1, addr, 6);
    p[7] = (uint8_t)(fn >> 24), p[8] = (uint8_t)(fn >> 16), p[9] = (uint8_t)(fn >> 8), p[10] = (uint8_t)fn;
    p[11] = inst;
    msg(0x0407, p, 12);
}
static void disconnected(const uint8_t *addr, uint32_t fn, uint8_t inst) {
    uint8_t p[13] = {0};
    memcpy(p + 1, addr, 6);
    p[7] = 0x13;
    p[8] = (uint8_t)(fn >> 24), p[9] = (uint8_t)(fn >> 16), p[10] = (uint8_t)(fn >> 8), p[11] = (uint8_t)fn;
    p[12] = inst;
    msg(0x0409, p, 13);
}
static void tick(uint32_t ms) {
    static const uint8_t v[1] = {0};
    clock_ms += ms;
    msg(0x6301, v, 1);
}
static void rx(const uint8_t *data, uint16_t n) {
#if WCP_V6
    uint8_t payload[3 + 48] = {0, (uint8_t)n, (uint8_t)(n >> 8)};
    if (n > 48) {
        printf("TEST FAIL oversized simulated RX\n");
        return;
    }
    memcpy(payload + 3, data, n);
    msg(0x6300, payload, 3u + n);
#else
    static const uint8_t marker = 0;
    uint16_t len = n;
    struct test_pnode node[3] = {{&marker, 1}, {(const uint8_t *)&len, 2}, {data, n}};
    uint32_t i;
    for (i = 0; i < nhandlers; i++)
        if (handler_op[i] == 0x6300)
            handlers[i](handler, 0x6300, 3, node);
#endif
}
static void step(const char *s) { printf("EV step %s\n", s); }

int main(int argc, char **argv) {
    static const uint8_t answer[4] = {0xff, 0x5a, 0x00, 0x1d};
    uint32_t i;
    if (argc != 2)
        return 2;
    scenario = argv[1];
    wcp_register_entry(handler);
    if (is("normal")) {
        connected(A, 0, 2, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        step("spp");
        connected(A, 0, 1, 0);
        step("tick100");
        tick(100);
        step("tick700");
        tick(700);
        step("disconnect23");
        wcp_disconnect(&dm_obj, 0x23, 0);
        step("disconnect1");
        wcp_disconnect(&dm_obj, 0x1, 0);
        step("rx");
        rx(answer, 4);
        step("tick800");
        tick(800);
        step("connect2");
        clock_ms += 30000;
        wcp_connect(&dm_obj, 0x20, A_BE, 0x20, 0);
        step("spp_end");
        disconnected(A, 1, 0);
        step("disconnect23b");
        wcp_disconnect(&dm_obj, 0x23, 0);
    } else if (is("le") || is("masked_address") || is("foreign_peer") || is("spp_call")) {
        connected(A, 0, 2, 0);
        step("connect");
        wcp_connect(&dm_obj, is("spp_call") ? 1 : WCP_V5 ? 0x400 : 0x6,
                    is("le") ? A_LE : is("masked_address") ? A_BE | 0xabcd000000000000ull
                                                       : is("foreign_peer") ? B_BE : A_BE,
                    is("spp_call") ? 1 : WCP_V5 ? 0x400 : 0x6, 0);
    } else if (is("other_profiles")) {
        static const uint32_t other[] = {2, 4, 6, 0x20, 0x401, 0x800};
        connected(A, 0, 2, 0);
        for (i = 0; i < sizeof(other) / sizeof(other[0]); i++) {
            printf("EV step other%u\n", i);
            wcp_connect(&dm_obj, other[i], A_BE, other[i], 0);
        }
    } else if (is("no_hfp") || is("hfp_error") || is("hfp_disconnected")) {
        if (is("hfp_error"))
            connected(A, 1, 2, 0);
        if (is("hfp_disconnected")) {
            connected(A, 0, 2, 0);
            disconnected(A, 2, 0);
        }
        connected(A, 0, 4, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
    } else if (is("limits")) {
        static const uint32_t gaps[] = {0, 5000, 15000, 20000, 19999, 1, 20000, 20000};
        connected(A, 0, 2, 0);
        for (i = 0; i < sizeof(gaps) / sizeof(gaps[0]); i++) {
            clock_ms += gaps[i];
            printf("EV step c%u\n", i);
            wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        }
    } else if (is("spp_active")) {
        connected(A, 0, 2, 0);
        connected(A, 0, 1, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
    } else if (is("retry")) {
        connected(A, 0, 2, 0);
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        connected(A, 0, 1, 1);
        for (i = 0; i < 40; i++)
            tick(800);
    } else if (is("echo_detection")) {
        static const uint8_t detection[6] = {0xff, 0x55, 0x02, 0x00, 0xee, 0x10};
        connected(A, 0, 2, 0);
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        connected(A, 0, 1, 0);
        rx(detection, sizeof(detection));
        for (i = 0; i < 5; i++)
            tick(800);
    } else if (is("v6_link") || is("v6_invalid") || is("v6_retry") ||
               is("v6_cap") || is("v6_teardown")) {
        static const uint8_t detection[6] = {0xff, 0x55, 0x02, 0x00, 0xee, 0x10};
        static const uint8_t synack[29] = {0xff, 0x5a, 0x00, 0x1d, 0xc0, 0xc0, 0x24, 0x00, 0xe6,
                                           0x01, 0x7f, 0xff, 0xff, 0x07, 0xd0, 0x00, 0x16, 0x1e,
                                           0x01, 0x01, 0x00, 0x02, 0x02, 0x01, 0x01, 0x03, 0x02,
                                           0x01, 0x69};
        static const uint8_t control[16] = {0xff, 0x5a, 0x00, 0x10, 0x40, 0x4e, 0x24, 0x01,
                                            0xe4, 0x40, 0x40, 0x00, 0x06, 0x1d, 0x00, 0x5d};
        uint8_t bad[29];
        connected(A, 0, 2, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        step("spp");
        connected(A, 0, 1, 0);
        if (is("v6_invalid")) {
            step("early"); rx(synack, sizeof(synack));
            step("short_detection"); rx(detection, 5);
        }
        if (is("v6_retry")) {
            step("before_detect_retry"); tick(699);
            step("detect_retry"); tick(1);
        }
        step("detection"); rx(detection, sizeof(detection));
        if (is("v6_cap")) {
            for (i = 0; i < 30; i++) tick(2000);
        } else if (is("v6_teardown")) {
            step("disconnect"); disconnected(A, 1, 0);
            step("after_disconnect"); tick(3000);
            step("reconnect"); connected(A, 0, 1, 0);
        } else {
            if (is("v6_retry")) {
                step("before_syn_retry"); tick(1999);
                step("syn_retry"); tick(1);
            }
            if (is("v6_invalid")) {
                memcpy(bad, synack, sizeof(bad)); bad[8] ^= 1;
                step("bad_checksum"); rx(bad, sizeof(bad));
                memcpy(bad, synack, sizeof(bad)); bad[6] = 0x25; bad[8]--;
                step("wrong_pan"); rx(bad, sizeof(bad));
                memcpy(bad, synack, sizeof(bad)); bad[4] = 0x40; bad[8] += 0x80;
                step("ack_only"); rx(bad, sizeof(bad));
                memcpy(bad, synack, sizeof(bad)); bad[3] = 0x1e; bad[8]--;
                step("wrong_length"); rx(bad, sizeof(bad));
                step("short_header"); rx(synack, 8);
            }
            step("synack"); rx(synack, sizeof(synack));
            step("control"); rx(control, sizeof(control));
            step("duplicate_synack"); rx(synack, sizeof(synack));
            step("after_link"); tick(5000);
        }
    } else if (is("disconnect_idle")) {
        connected(A, 0, 2, 0);
        step("disconnect");
        wcp_disconnect(&dm_obj, 0x23, 0);
    } else {
        printf("TEST FAIL unknown scenario\n");
        return 2;
    }
    printf("TEST complete\n");
    return 0;
}
