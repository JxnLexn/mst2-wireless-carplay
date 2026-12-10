/* Host simulator for the read-only E0 adf2 probe.
 * It answers 0xADF0 reads from a user-supplied exact module image, emulates
 * copied RAM and its uncached alias, and injects selected error scenarios.
 * Full simulator output contains image-derived bytes and stays private.
 */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void wcp_register_entry(void *handler);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag);

static uint8_t *img;
static long img_len;
static uint64_t clock_ms = 1000000;
static int pending;
static uint32_t req_addr, req_len, requests, phase = 1;
static const char *scenario;
static uint8_t hl_mem[64];
static void *handler[1] = {hl_mem};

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
    req_addr = *(const uint32_t *)p[0].ptr;
    req_len = *(const uint16_t *)p[1].ptr;
    pending = 1;
    requests++;
    printf("TEST request %u 0x%08x %u\n", requests, req_addr, req_len);
}

/* Flash source of a cached or uncached RAM address, or zero. */
static uint32_t source(uint32_t a) {
    if (a >= 0x3c000000u && a < 0x3c200000u)
        a -= 0x20000000u;
    if (a >= 0x1c10ffbcu && a < 0x1c1243a4u)
        return a - 0x1c10ffbcu + 0x1838effcu;
    if (a >= 0x1c1243a4u && a < 0x1c124492u)
        return a - 0x1c1243a4u + 0x183a33e4u;
    return 0;
}

static void module_memory(uint32_t a, uint32_t n, uint8_t *out) {
    uint32_t i, src = source(a);
    for (i = 0; i < n; i++) {
        if (src)
            out[i] = img[src - 0x18010000u + i];
        else
            out[i] = (a >= 0x3c126000u && a < 0x3c127000u) ? 0 : (uint8_t)((a + i) * 7u >> 3);
    }
    if (!strcmp(scenario, "mirror") && a == 0x3c110178u)
        out[5] ^= 0xff; /* uncached alias differs from cached address */
    if (!strcmp(scenario, "changed") && phase >= 2 && a == 0x3c126500u)
        out[7] ^= 0x01; /* one code-window byte changes after round 1 */
}

static void deliver(const uint8_t *msg, uint32_t len) { wcp_rx(0, hl_mem, msg, len, 0); }

static void noise(void) {
    uint8_t m[4] = {0x01, 0x01, 0, 0};
    deliver(m, 4);
}

/* Answer pending requests until the probe has no new request. */
static void serve(void) {
    static uint8_t m[4 + 2 + 256];
    while (pending) {
        pending = 0;
        if (!strcmp(scenario, "error") && requests == 3) {
            uint8_t e[8] = {0xfe, 0xa0, 4, 0, 0, 1, 0xad, 0xf0};
            deliver(e, 8);
            continue;
        }
        if (!strcmp(scenario, "timeout") && requests == 4) {
            clock_ms += 10001;
            noise();
            continue;
        }
        uint32_t n = req_len;
        if (!strcmp(scenario, "length") && requests == 6)
            n = req_len - 1;
        m[0] = 0xf0, m[1] = 0xad, m[2] = (uint8_t)(n + 2), m[3] = (uint8_t)((n + 2) >> 8);
        m[4] = (uint8_t)(n >> 8), m[5] = (uint8_t)n;
        module_memory(req_addr, n, m + 6);
        clock_ms += 20;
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
    wcp_register_entry(handler);
    noise();
    serve();
    printf("TEST before 0xa503: %u requests\n", requests);
    if (!strcmp(scenario, "early")) {
        /* No request should be sent before 0xA503, even after an hour. */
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
    phase = 2;
    clock_ms += 2000;
    noise();
    serve();
    printf("TEST after 301 s: %u requests\n", requests);
    clock_ms += 590000;
    noise();
    serve();
    printf("TEST after 891 s: %u requests\n", requests);
    phase = 3;
    clock_ms += 10000;
    noise();
    serve();
    printf("TEST after 901 s: %u requests\n", requests);
    clock_ms += 3600000;
    noise();
    deliver(ap, sizeof ap);
    serve();
    printf("TEST at end: %u requests\n", requests);
    return 0;
}
