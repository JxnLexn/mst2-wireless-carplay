/* Host simulator for the bounded E1 write-and-restore probe.
 * It answers 0xADF0 reads from a user-supplied image and applies 0xADF4
 * writes to a simulated RAM window. Scenarios inject failures before and
 * after writing. Full simulator output contains image-derived bytes.
 */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void wcp_register_entry(void *handler);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag);

#define TARGET 0x3c126000u
static uint8_t *img;
static long img_len;
static uint64_t clock_ms = 1000000;
static int pending;
static uint32_t req_code, req_addr, req_arg, requests, writes;
static const char *scenario;
static uint8_t hl_mem[64];
static void *handler[1] = {hl_mem};
static uint8_t ram[256], ram0[256]; /* target window and original contents */
static int table_flip;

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
    int ok = count == 2 && p[0].size == 4 &&
             ((code == 0xadf0 && p[1].size == 2) || (code == 0xadf4 && p[1].size == 4));
    if (!ok) {
        printf("TEST ERROR unexpected request 0x%04x\n", code);
        exit(2);
    }
    if (pending) {
        printf("TEST ERROR second request pending\n");
        exit(2);
    }
    req_code = code;
    req_addr = *(const uint32_t *)p[0].ptr;
    req_arg = code == 0xadf4 ? *(const uint32_t *)p[1].ptr : *(const uint16_t *)p[1].ptr;
    pending = 1;
    requests++;
    if (code == 0xadf4) {
        writes++;
        printf("TEST write %u 0x%08x 0x%08x\n", requests, req_addr, req_arg);
        if (req_addr != TARGET) {
            printf("TEST ERROR write target 0x%08x\n", req_addr);
            exit(2);
        }
    } else {
        printf("TEST read %u 0x%08x %u\n", requests, req_addr, req_arg);
    }
}

static uint32_t source(uint32_t a) {
    if (a >= 0x3c000000u && a < 0x3c200000u)
        a -= 0x20000000u;
    if (a >= 0x1c10ffbcu && a < 0x1c1243a4u)
        return a - 0x1c10ffbcu + 0x1838effcu;
    if (a >= 0x1c1243a4u && a < 0x1c124492u)
        return a - 0x1c1243a4u + 0x183a33e4u;
    return 0;
}

static void module_read(uint32_t a, uint32_t n, uint8_t *out) {
    uint32_t i, src = source(a);
    for (i = 0; i < n; i++)
        out[i] = a == TARGET ? ram[i] : src ? img[src - 0x18010000u + i] : 0x55;
    if (is("mirror") && a == 0x3c110178u)
        out[5] ^= 0xff;
    if (table_flip && a == 0x1c1243ecu)
        out[10] ^= 0x01;
}

static void module_write(uint32_t a, uint32_t v) {
    if (is("ineffective"))
        return;
    if (is("byteorder")) {
        ram[0] = (uint8_t)v, ram[1] = (uint8_t)(v >> 8), ram[2] = (uint8_t)(v >> 16), ram[3] = (uint8_t)(v >> 24);
        return;
    }
    ram[0] = (uint8_t)(v >> 24), ram[1] = (uint8_t)(v >> 16), ram[2] = (uint8_t)(v >> 8), ram[3] = (uint8_t)v;
    if (is("sideeffect"))
        ram[100] ^= 0x10;
    if (is("table"))
        table_flip = 1;
}

static void deliver(const uint8_t *msg, uint32_t len) { wcp_rx(0, hl_mem, msg, len, 0); }

static void noise(void) {
    uint8_t m[4] = {0x01, 0x01, 0, 0};
    deliver(m, 4);
}

static void serve(void) {
    static uint8_t m[4 + 2 + 256];
    while (pending) {
        pending = 0;
        clock_ms += 20;
        if (req_code == 0xadf4) {
            if (is("error")) {
                uint8_t e[8] = {0xfe, 0xa0, 4, 0, 0, 1, 0xad, 0xf4};
                deliver(e, 8);
                continue;
            }
            if (is("timeout")) {
                module_write(req_addr, req_arg); /* write occurred but reply is lost */
                clock_ms += 10001;
                noise();
                continue;
            }
            module_write(req_addr, req_arg);
            uint8_t r[8] = {0xf4, 0xad, 2, 0, 0, is("status") ? 1 : 0, 0, 0};
            if (is("length")) {
                r[2] = 4;
                deliver(r, 8);
            } else {
                deliver(r, 6);
            }
            continue;
        }
        uint32_t n = req_arg;
        m[0] = 0xf0, m[1] = 0xad, m[2] = (uint8_t)(n + 2), m[3] = (uint8_t)((n + 2) >> 8);
        m[4] = (uint8_t)(n >> 8), m[5] = (uint8_t)n;
        module_read(req_addr, n, m + 6);
        deliver(m, 6 + n);
    }
}

int main(int argc, char **argv) {
    FILE *f;
    uint32_t i, x = 0x12345678u;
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
    for (i = 0; i < 256; i++) {
        x = x * 1103515245u + 12345u;
        ram[i] = (uint8_t)(x >> 16);
    }
    if (is("pattern"))
        ram[0] = 0xc3, ram[1] = 0x5a, ram[2] = 0x3c, ram[3] = 0xa5;
    memcpy(ram0, ram, sizeof ram);
    wcp_register_entry(handler);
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
    printf("TEST after round 1: %u requests, %u writes\n", requests, writes);
    clock_ms += 299000;
    noise();
    serve();
    printf("TEST after 299 s: %u requests\n", requests);
    clock_ms += 2000;
    noise();
    serve();
    printf("TEST after 301 s: %u requests\n", requests);
    clock_ms += 3600000;
    noise();
    deliver(ap, sizeof ap);
    serve();
    printf("TEST at end: %u requests, %u writes\n", requests, writes);
    printf("TEST RAM %s\n", memcmp(ram, ram0, sizeof ram) ? "changed" : "restored");
    return 0;
}
