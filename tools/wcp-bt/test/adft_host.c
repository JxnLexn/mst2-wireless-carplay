/* Host simulator for the read-only O8 module-clock probe.
 * It serves image-derived dispatcher bytes and a 48-bit millisecond SYSTIM
 * counter in the cached kernel time block. Error scenarios exercise stopping
 * behavior. Full simulator output can contain image-derived bytes.
 */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void wcp_register_entry(void *handler);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag);

#define TIMEBLK 0x1c04feb8u
static uint8_t *img;
static long img_len;
static uint64_t clock_ms = 1000000;
static uint64_t module_start_ms; /* simulated module-start time */
static int pending;
static uint32_t req_code, req_addr, req_arg, requests, time_reads;
static const char *scenario;
static uint8_t hl_mem[64];
static void *handler[1] = {hl_mem};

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

struct param {
    const void *ptr;
    uint16_t size;
    uint16_t pad;
};
void test_queue(void *hl, uint32_t code, uint32_t count, const void *params, char flag) {
    const struct param *p = params;
    if (code != 0xadf0 || count != 2 || p[0].size != 4 || p[1].size != 2) {
        printf("TEST ERROR unexpected request 0x%04x\n", code);
        exit(2);
    }
    if (pending) {
        printf("TEST ERROR second request pending\n");
        exit(2);
    }
    req_code = code;
    req_addr = *(const uint32_t *)p[0].ptr;
    req_arg = *(const uint16_t *)p[1].ptr;
    pending = 1;
    requests++;
    printf("TEST request %u 0x%08x %u\n", requests, req_addr, req_arg);
    if (req_addr >= 0x3c000000u && req_addr < 0x40000000u) {
        printf("TEST ERROR uncached alias address\n");
        exit(2);
    }
}

static uint32_t source(uint32_t a) {
    if (a >= 0x1c10ffbcu && a < 0x1c1243a4u)
        return a - 0x1c10ffbcu + 0x1838effcu;
    return 0;
}

static void module_read(uint32_t a, uint32_t n, uint8_t *out) {
    uint32_t i, src = source(a);
    if (a == TIMEBLK) {
        uint64_t t = clock_ms - module_start_ms;
        for (i = 0; i < n; i++)
            out[i] = (uint8_t)(0x40 + i);
        out[24] = (uint8_t)(t >> 24), out[25] = (uint8_t)(t >> 16), out[26] = (uint8_t)(t >> 8), out[27] = (uint8_t)t;
        out[28] = (uint8_t)(t >> 40), out[29] = (uint8_t)(t >> 32);
        time_reads++;
        return;
    }
    for (i = 0; i < n; i++)
        out[i] = src ? img[src - 0x18010000u + i] : 0x55;
    if (is("dispatcher") && a == 0x1c110178u)
        out[7] ^= 0x20;
}

static void deliver(const uint8_t *msg, uint32_t len) { wcp_rx(0, hl_mem, msg, len, 0); }

static void noise(void) {
    uint8_t m[4] = {0x01, 0x01, 0, 0};
    deliver(m, 4);
}

static void serve(void) {
    static uint8_t m[4 + 2 + 256];
    while (pending) {
        uint32_t n = req_arg;
        pending = 0;
        clock_ms += 20;
        if (requests == 3 && is("error")) {
            uint8_t e[8] = {0xfe, 0xa0, 4, 0, 0, 1, 0xad, 0xf0};
            deliver(e, 8);
            continue;
        }
        if (requests == 2 && is("timeout")) {
            clock_ms += 10001;
            noise();
            continue;
        }
        m[0] = 0xf0, m[1] = 0xad, m[2] = (uint8_t)(n + 2), m[3] = (uint8_t)((n + 2) >> 8);
        m[4] = (uint8_t)(n >> 8), m[5] = (uint8_t)n;
        module_read(req_addr, n, m + 6);
        if (requests == 2 && is("length")) {
            m[2] = (uint8_t)(n + 1), m[5] = (uint8_t)(n - 1);
            deliver(m, 6 + n - 1);
            continue;
        }
        deliver(m, 6 + n);
    }
}

int main(int argc, char **argv) {
    FILE *f;
    uint8_t ap[4 + 13] = {0x03, 0xa5, 13, 0};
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
    /* Normal: module starts 3 s before WA. Old: uptime exceeds 2^32 ms. */
    module_start_ms = is("old") ? clock_ms - 4400000000ull : clock_ms - 3000;
    wcp_register_entry(handler);
    clock_ms += 25000; /* AP start 25 s after WA registration */
    noise();
    serve();
    printf("TEST before 0xa503: %u requests\n", requests);
    if (is("early")) {
        clock_ms += 3600000;
        noise();
        serve();
        printf("TEST without 0xa503 after one hour: %u requests\n", requests);
        return 0;
    }
    deliver(ap, sizeof ap);
    serve();
    printf("TEST after round 1: %u requests\n", requests);
    clock_ms += 299000;
    noise();
    serve();
    printf("TEST after 299 s: %u requests\n", requests);
    clock_ms += 2000;
    noise();
    serve();
    printf("TEST after 301 s: %u requests\n", requests);
    clock_ms += 598000;
    noise();
    serve();
    printf("TEST after 899 s: %u requests\n", requests);
    clock_ms += 2000;
    noise();
    serve();
    printf("TEST after 901 s: %u requests\n", requests);
    clock_ms += 3600000;
    noise();
    deliver(ap, sizeof ap);
    serve();
    printf("TEST at end: %u requests, %u time reads\n", requests, time_reads);
    return 0;
}
