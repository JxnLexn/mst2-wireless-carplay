/* Synthetic host for the V7b-2a coprocessor probe.
 * No vehicle connection or OEM certificate is used.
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
        printf("TEST FAIL log called with wrong object\n");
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
static const uint8_t *rx_data;
static uint16_t rx_n;
static int in_handler;
uint16_t *test_parse(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag) {
    static const uint8_t marker = 0;
    uint32_t i, op = len >= 2 ? (uint32_t)(buf[0] | (buf[1] << 8)) : 0;
    struct test_pnode node[3];
    uint32_t count = 0;
    if (op == 0x6300 && rx_data) {
        static uint16_t n;
        n = rx_n;
        node[0] = (struct test_pnode){&marker, 1};
        node[1] = (struct test_pnode){(const uint8_t *)&n, 2};
        node[2] = (struct test_pnode){rx_data, n};
        count = 3;
        rx_data = 0;
    } else if ((op == 0x6302 || op == 0x6200) && len >= 6) {
        node[0] = (struct test_pnode){buf + 4, 1};
        node[1] = (struct test_pnode){buf + 5, 1};
        count = 2;
    } else if (op == 0x6301 && len >= 5) {
        node[0] = (struct test_pnode){buf + 4, 1};
        count = 1;
    }
    if (count) {
        in_handler = 1;
        for (i = 0; i < nhandlers; i++)
            if (handler_op[i] == op)
                handlers[i](handler, op, count, node);
        in_handler = 0;
    }
    return out;
}
static int cfg_fd = -1;
static FILE *cfg_file;

#define CHIP_FD 9
static const char *chip_mode(void) {
    const char *m = getenv("WCP_CHIP");
    return m ? m : "gut";
}
static int chip_is(const char *m) { return !strcmp(chip_mode(), m); }
static int chip_open, chip_locked, chip_reg = -1, chip_started, chip_fail_streak;
static uint64_t chip_busy_until;
static uint32_t chip_fails, chip_xfers, chip_speed = 40000;
static uint8_t chip_cert(uint32_t i) { return (uint8_t)(i * 7 + 3); }
static uint8_t chip_chal[20];
static uint8_t chip_sigb(uint32_t i) { return (uint8_t)(0xa5 ^ i ^ chip_chal[i % 20]); }
struct i2c_hdr_t {
    uint32_t addr, fmt, len, stop;
};
struct i2c_sr_t {
    uint32_t addr, fmt, slen, rlen, stop;
};
static int chip_reply(uint32_t reg, uint8_t *d, uint32_t n) {
    uint32_t i;
    if (reg == 0x00 && n == 1)
        d[0] = 0x05;
    else if (reg == 0x00 && n == 4)
        d[0] = 0x05, d[1] = 0x01, d[2] = 0x02, d[3] = 0x00;
    else if (reg == 0x30 && n == 2)
        d[0] = chip_is("zertlang") ? 0x07 : 0x03, d[1] = chip_is("zertlang") ? 0xd0 : 0x8c;
    else if (reg >= 0x31 && reg <= 0x38 && n <= 128) {
        for (i = 0; i < n; i++)
            d[i] = chip_cert((reg - 0x31) * 128 + i);
        if ((reg - 0x31) * 128 + n > 908)
            return -1;
    } else if (reg == 0x04 && n == 4)
        d[0] = 0, d[1] = 0, d[2] = 0, d[3] = 0x42;
    else if (reg == 0x10 && n == 1)
        d[0] = chip_started ? (chip_is("fehlerbit") ? 0x80 : 0x10) : 0x00;
    else if (reg == 0x11 && n == 2)
        d[0] = 0x00, d[1] = 0x80;
    else if (reg == 0x12 && n <= 128) {
        for (i = 0; i < n; i++)
            d[i] = chip_sigb(i);
    } else
        return -1;
    return 0;
}
int test_devctl(int fd, int dcmd, void *data, uint32_t n, int *info) {
    uint32_t c = (uint32_t)dcmd;
    struct i2c_hdr_t *h = data;
    uint8_t *d = (uint8_t *)data + 16;
    struct i2c_sr_t *sr = data;
    uint8_t *srd = (uint8_t *)data + 20;
    if (fd != CHIP_FD || !chip_open)
        printf("TEST FAIL devctl without open device\n");
    if (in_handler)
        printf("TEST FAIL chip access from receive handler\n");
    if (c == 0x508 || c == 0x509) {
        if (data || n || info)
            printf("TEST FAIL LOCK/UNLOCK with data\n");
        if (c == 0x508 && chip_is("lockfehl")) {
            printf("EV chip lock -> 16\n");
            return 16;
        }
        if (c == 0x508 ? chip_locked : !chip_locked)
            printf("TEST FAIL duplicate LOCK/UNLOCK\n");
        chip_locked = c == 0x508;
        printf("EV chip %s\n", c == 0x508 ? "lock" : "unlock");
        return 0;
    }
    if (c == 0x80040502u) {
        uint32_t v = 0;
        if (!data || n != 4 || info || !chip_locked)
            printf("TEST FAIL SET_BUS_SPEED without LOCK or wrong size\n");
        else
            memcpy(&v, data, 4);
        printf("EV chip speed %u\n", v);
        if (chip_is("taktfehl"))
            return 22;
        chip_speed = v;
        return 0;
    }
    if (c != 0x80100505u && c != 0xc0140507u) {
        printf("TEST FAIL unexpected DCMD 0x%x\n", c);
        return 22;
    }
    if (!chip_locked)
        printf("TEST FAIL transfer without LOCK\n");
    if (c == 0x80100505u) {

        if (!h || info || h->addr != 0x11 || h->fmt != 2 || n != 16 + h->len || !h->len || h->len > 160)
            printf("TEST FAIL I2C header addr=0x%x fmt=%u stop=%u len=%u n=%u\n", h ? h->addr : 0,
                   h ? h->fmt : 0, h ? h->stop : 0, h ? h->len : 0, n);
        if (!h->stop) {
            printf("TEST FAIL SEND with stop=0 (probe must use SENDRECV)\n");
            chip_reg = d[0];
            return 0;
        }
        if (h->len == 1) {
            printf("TEST FAIL register-only SEND with stop=1 (bridge: EINVAL to EIO)\n");
            return 5;
        }
    } else {

        if (!sr || info || sr->addr != 0x11 || sr->fmt != 2 || sr->slen != 1 || !sr->rlen || sr->rlen > 160 ||
            sr->stop != 1 || n != 20 + sr->rlen)
            printf("TEST FAIL SENDRECV header addr=0x%x fmt=%u send=%u recv=%u stop=%u n=%u\n",
                   sr ? sr->addr : 0, sr ? sr->fmt : 0, sr ? sr->slen : 0, sr ? sr->rlen : 0, sr ? sr->stop : 0,
                   n);
    }
    chip_xfers++;
    if (chip_is("nack") || chip_is("taktfehl") || (chip_is("takt") && chip_speed != 50000) ||
        clock_ms < chip_busy_until || (chip_is("langsam") && chip_started) ||
        (chip_is("busy") && chip_fail_streak < 3) || (chip_is("zaeh") && chip_fail_streak < 150)) {
        chip_fails++;
        chip_fail_streak++;
        return 5;
    }
    chip_fail_streak = 0;
    if (c == 0x80100505u) {
        chip_reg = d[0];
        if (chip_reg == 0x20 && h->len == 23 && d[1] == 0x00 && d[2] == 0x14) {
            memcpy(chip_chal, d + 3, 20);
            printf("EV chip write 0x20 len=%u\n", h->len - 1);
        } else if (chip_reg == 0x10 && h->len == 2 && d[1] == 0x01) {
            chip_started = 1;
            chip_busy_until = clock_ms + 300;
            printf("EV chip write 0x10 = 01\n");
        } else {
            printf("TEST FAIL write to register 0x%02x len=%u\n", chip_reg, h->len - 1);
        }
        return 0;
    }
    chip_reg = srd[0];
    if (chip_reply((uint32_t)chip_reg, srd, sr->rlen)) {
        printf("TEST FAIL read without valid register 0x%x len=%u\n", (unsigned)chip_reg, sr->rlen);
        return 5;
    }
    printf("EV chip read 0x%02x len=%u\n", chip_reg, sr->rlen);
    chip_reg = -1;
    return 0;
}
struct tv_t {
    int32_t sec, usec;
};
int test_select(int nfds, void *r, void *w, void *e, void *tv) {
    struct tv_t *p = tv;
    if (nfds || r || w || e || !p || p->sec || p->usec != 5000)
        printf("TEST FAIL select used for more than a delay\n");
    else
        clock_ms += 5;
    return 0;
}

int test_open(const char *path, int flags) {
    const char *f = getenv("WCP_CFG");
    if (!strcmp(path, "/dev/i2c99")) {
        printf("EV chip open flags=%d\n", flags);
        if (flags != 2 || chip_open)
            printf("TEST FAIL chip open with wrong flags or duplicate open\n");
        if (chip_is("keinopen"))
            return -1;
        chip_open = 1;
        return CHIP_FD;
    }
    printf("EV open %s flags=%d\n", path, flags);
    if (strcmp(path, "/tsd/etc/sal/carplay/iap2.cfg") || flags != 0)
        printf("TEST FAIL open path or flags mismatch\n");
    if (!f || !(cfg_file = fopen(f, "rb")))
        return -1;
    return cfg_fd = 7;
}
int test_read(int fd, void *buf, uint32_t n) {
    const char *c = getenv("WCP_CFG_CHUNK");
    uint32_t k = c ? (uint32_t)atoi(c) : 256;
    if (fd != cfg_fd || !cfg_file) {
        printf("TEST FAIL read called with wrong fd\n");
        return -1;
    }
    return (int)fread(buf, 1, k < n ? k : n, cfg_file);
}
int test_close(int fd) {
    if (fd == CHIP_FD) {
        if (!chip_open || chip_locked)
            printf("TEST FAIL chip close without open or while locked\n");
        chip_open = 0;
        printf("EV chip close transfers=%u failed_attempts=%u\n", chip_xfers, chip_fails);
        return 0;
    }
    if (fd != cfg_fd || !cfg_file)
        printf("TEST FAIL close called with wrong fd\n");
    else
        fclose(cfg_file);
    cfg_file = 0;
    cfg_fd = -1;
    printf("EV close\n");
    return 0;
}

static int is(const char *s);
static int modul_manuell(void) { return is("teile") || is("mitten") || is("warten"); }
static uint8_t cfm_inst[64], cfm_status[64];
static uint32_t cfm_head, cfm_tail, modul_offen, modul_abgelehnt;
void test_queue(void *hl, uint32_t code, uint32_t count, const void *params, char flag) {
    const struct hif_param *p = params;
    uint32_t i;
    if (code == 0x6200 && count == 3 && !modul_manuell() && cfm_tail - cfm_head < 64) {
        uint8_t st = modul_offen ? 7 : 0;
        if (st) {
            modul_abgelehnt++;
            printf("EV module rejected (status 7, previous 0x6200 unconfirmed)\n");
        }
        modul_offen = 1;
        cfm_inst[cfm_tail % 64] = *(const uint8_t *)p[0].ptr;
        cfm_status[cfm_tail % 64] = st;
        cfm_tail++;
    }
    if (hl != hl_mem)
        printf("TEST FAIL send called with wrong HifLib\n");
    if (in_handler)
        printf("TEST FAIL send from receive handler\n");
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
        printf("TEST FAIL ConnectDevice called with wrong object\n");
    printf("EV connect r1=0x%x fn=0x%x inst=%u addr=%012llx\n", r1, function, instance,
           (unsigned long long)bdaddr);
}
void test_disconnect(void *dm, uint32_t function, uint32_t instance) {
    if (dm != &dm_obj)
        printf("TEST FAIL DisconnectDevice called with wrong object\n");
    printf("EV disconnect fn=0x%x inst=%u\n", function, instance);
}

static void msg(uint32_t opcode, const uint8_t *payload, uint32_t n) {
    uint8_t buf[64];
    uint16_t out[8];
    static int depth;
    buf[0] = (uint8_t)opcode, buf[1] = (uint8_t)(opcode >> 8), buf[2] = (uint8_t)n, buf[3] = (uint8_t)(n >> 8);
    memcpy(buf + 4, payload, n);
    wcp_rx(out, hl_mem, buf, 4 + n, 0);
    if (depth)
        return;
    depth = 1;
    while (cfm_head != cfm_tail) {
        uint8_t c[2] = {cfm_inst[cfm_head % 64], cfm_status[cfm_head % 64]};
        cfm_head++;
        if (!c[1])
            modul_offen = 0;
        msg(0x6200, c, 2);
    }
    depth = 0;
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
    uint8_t p[3 + 40] = {0, (uint8_t)n, (uint8_t)(n >> 8)};
    rx_data = data, rx_n = n;
    memcpy(p + 3, data, n < 40 ? n : 40);
    msg(0x6300, p, 3u + (n < 40 ? n : 40));
}
static void step(const char *s) { printf("EV step %s\n", s); }
static void hifmsg2(uint32_t op, uint8_t a, uint8_t b) {
    uint8_t p[2] = {a, b};
    msg(op, p, 2);
}

static uint32_t mk(uint8_t *o, uint8_t ctrl, uint8_t psn, uint8_t pan, uint8_t sess, const uint8_t *pl,
                   uint32_t n) {
    uint32_t len = n ? 10 + n : 9, i, s = 0;
    o[0] = 0xff, o[1] = 0x5a, o[2] = (uint8_t)(len >> 8), o[3] = (uint8_t)len;
    o[4] = ctrl, o[5] = psn, o[6] = pan, o[7] = sess, o[8] = 0;
    for (i = 0; i < 8; i++)
        s += o[i];
    o[8] = (uint8_t)(-s);
    if (n) {
        memcpy(o + 9, pl, n);
        for (i = 0, s = 0; i < n; i++)
            s += pl[i];
        o[9 + n] = (uint8_t)(-s);
    }
    return len;
}
static uint8_t pk[2][1400];
static uint32_t pkn[2];

static void ctl(uint8_t psn, uint8_t pan, uint8_t sess, uint16_t id) {
    uint8_t m[6] = {0x40, 0x40, 0x00, 0x06, (uint8_t)(id >> 8), (uint8_t)id};
    pkn[0] = mk(pk[0], 0x40, psn, pan, sess, m, 6);
    rx(pk[0], (uint16_t)pkn[0]);
}

static void ctlp(uint8_t psn, uint8_t pan, uint8_t sess, uint16_t id, const uint8_t *par, uint32_t n) {
    uint8_t m[64];
    uint32_t len = 10 + n;
    m[0] = 0x40, m[1] = 0x40, m[2] = (uint8_t)(len >> 8), m[3] = (uint8_t)len;
    m[4] = (uint8_t)(id >> 8), m[5] = (uint8_t)id;
    m[6] = (uint8_t)((n + 4) >> 8), m[7] = (uint8_t)(n + 4), m[8] = 0, m[9] = 0;
    memcpy(m + 10, par, n);
    pkn[0] = mk(pk[0], 0x40, psn, pan, sess, m, len);
    rx(pk[0], (uint16_t)pkn[0]);
}
static void ack(uint8_t psn, uint8_t pan) {
    pkn[0] = mk(pk[0], 0x40, psn, pan, 0, 0, 0);
    rx(pk[0], (uint16_t)pkn[0]);
}

static void cfm(void) { hifmsg2(0x6200, 0, 0); }

static void link_up_manuell(const uint8_t *detect, const uint8_t *synack) {
    connected(A, 0, 1, 0);
    cfm();
    rx(detect, 6);
    cfm();
    rx(synack, 29);
    cfm();
    step("link");
}
static void link_up(const uint8_t *detect, const uint8_t *synack) {
    connected(A, 0, 2, 0);
    wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
    connected(A, 0, 1, 0);
    rx(detect, 6);
    rx(synack, 29);
    step("link");
}

int main(int argc, char **argv) {
    static const uint8_t detect[6] = {0xff, 0x55, 0x02, 0x00, 0xee, 0x10};

    static const uint8_t synack[29] = {0xff, 0x5a, 0x00, 0x1d, 0xc0, 0xc0, 0x24, 0x00, 0xe6,
                                       0x01, 0x7f, 0xff, 0xff, 0x07, 0xd0, 0x00, 0x16, 0x1e,
                                       0x01, 0x01, 0x00, 0x02, 0x02, 0x01, 0x01, 0x03, 0x02,
                                       0x01, 0x69};
    static const uint8_t ctrl[16] = {0xff, 0x5a, 0x00, 0x10, 0x40, 0xc1, 0x24, 0x01, 0x71,
                                     0x40, 0x40, 0x00, 0x06, 0xaa, 0x00, 0x00};
    uint8_t bad[29];
    uint32_t i;
    if (argc != 2)
        return 2;
    scenario = argv[1];
    wcp_register_entry(handler);
    if (is("normal")) {
        connected(A, 0, 2, 0);
        step("pim");
        wcp_connect(&dm_obj, 0x20, A_BE, 0x20, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        step("spp");
        connected(A, 0, 1, 0);
        step("tick100");
        tick(100);
        step("tick700");
        tick(700);
        step("trennen23");
        wcp_disconnect(&dm_obj, 0x23, 0);
        step("trennen1");
        wcp_disconnect(&dm_obj, 0x1, 0);
        step("rxanders");
        rx(ctrl, 16);
        step("rx");
        rx(detect, 6);
        step("rxdetect2");
        rx(detect, 6);
        step("tick800");
        tick(800);
        step("tick1300");
        tick(1300);
        step("synack");
        rx(synack, 29);
        step("tick5000");
        tick(5000);
        step("ctrl");
        rx(ctrl, 16);
        step("synack2");
        rx(synack, 29);
        step("tick3000");
        tick(3000);
        step("connect2");
        clock_ms += 30000;
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        step("sppende");
        disconnected(A, 1, 0);
        step("trennen23b");
        wcp_disconnect(&dm_obj, 0x23, 0);
    } else if (is("le") || is("maske") || is("fremd") || is("funktionspp") || is("andere")) {
        static const uint32_t others[] = {0x2, 0x4, 0x6, 0x20, 0x401, 0x800};
        uint32_t fn = is("funktionspp") ? 1 : 0x400;
        connected(A, 0, 2, 0);
        if (is("andere")) {
            for (i = 0; i < sizeof(others) / sizeof(others[0]); i++) {
                printf("EV step a%u\n", i);
                wcp_connect(&dm_obj, others[i], A_BE, others[i], 0);
            }
        } else {
            step("connect");
            wcp_connect(&dm_obj, fn, is("le") ? A_LE : is("maske") ? A_BE | 0xabcd000000000000ull
                                 : is("fremd") ? B_BE : A_BE,
                        fn, 0);
        }
    } else if (is("ohnehfp") || is("hfpstatus") || is("hfpgetrennt")) {
        if (is("hfpstatus"))
            connected(A, 1, 2, 0);
        if (is("hfpgetrennt")) {
            connected(A, 0, 2, 0);
            disconnected(A, 2, 0);
        }
        connected(A, 0, 4, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
    } else if (is("grenze")) {
        static const uint32_t gaps[] = {0, 5000, 15000, 20000, 19999, 1, 20000, 20000};
        connected(A, 0, 2, 0);
        for (i = 0; i < sizeof(gaps) / sizeof(gaps[0]); i++) {
            clock_ms += gaps[i];
            printf("EV step c%u\n", i);
            wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        }
    } else if (is("sppverbunden")) {
        connected(A, 0, 2, 0);
        connected(A, 0, 1, 0);
        step("connect");
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
    } else if (is("wiederholung")) {
        connected(A, 0, 2, 0);
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        connected(A, 0, 1, 1);
        for (i = 0; i < 40; i++)
            tick(800);
    } else if (is("synwiederholung")) {
        connected(A, 0, 2, 0);
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        connected(A, 0, 1, 0);
        rx(detect, 6);
        for (i = 0; i < 100; i++)
            tick(1000);
    } else if (is("falsch")) {
        connected(A, 0, 2, 0);
        wcp_connect(&dm_obj, 0x400, A_BE, 0x400, 0);
        connected(A, 0, 1, 0);
        step("synackfrueh");
        rx(synack, 29);
        step("detect5");
        rx(detect, 5);
        step("detect");
        rx(detect, 6);
        memcpy(bad, synack, 29);
        bad[8] ^= 1;
        step("pruefsumme");
        rx(bad, 29);
        memcpy(bad, synack, 29);
        bad[6] = 0x25, bad[8] = (uint8_t)(bad[8] - 1);
        step("pan");
        rx(bad, 29);
        memcpy(bad, synack, 29);
        bad[4] = 0x40, bad[8] = (uint8_t)(bad[8] + 0x80);
        step("nurack");
        rx(bad, 29);
        step("kurz");
        rx(synack, 8);
        step("gut");
        rx(synack, 29);
    } else if (is("ident")) {
        static const uint8_t rej[14] = {0x40, 0x40, 0x00, 0x0e, 0x1d, 0x03, 0x00, 0x04,
                                        0x00, 0x03, 0x00, 0x04, 0x00, 0x11};
        link_up(detect, synack);
        step("s1");
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("t1000");
        tick(1000);
        step("t1100");
        tick(1100);
        step("dup");
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("ack25");
        ack(0xc1, 0x25);
        step("t5000");
        tick(5000);
        step("acc");
        ctl(0xc2, 0x25, 1, 0x1d02);
        step("accdup");
        ctl(0xc2, 0x25, 1, 0x1d02);
        step("auth");
        ctl(0xc3, 0x25, 1, 0xaa00);
        step("t3000");
        tick(3000);
        step("s2");
        ctl(0xc4, 0x25, 1, 0x1d00);
        step("ack26");
        ack(0xc4, 0x26);
        step("s3");
        ctl(0xc5, 0x26, 1, 0x1d00);
        step("rej");
        pkn[0] = mk(pk[0], 0x40, 0xc6, 0x26, 1, rej, sizeof(rej));
        rx(pk[0], (uint16_t)pkn[0]);
        step("ende");
        disconnected(A, 1, 0);
    } else if (is("aufgeben")) {
        link_up(detect, synack);
        step("s1");
        ctl(0xc1, 0x24, 1, 0x1d00);
        for (i = 0; i < 5; i++) {
            printf("EV step t%u\n", i);
            tick(2000);
        }
        step("dup");
        ctl(0xc1, 0x24, 1, 0x1d00);
    } else if (is("geteilt")) {
        static const uint8_t m2[6] = {0x40, 0x40, 0x00, 0x06, 0x1d, 0x02};
        static const uint8_t m3[6] = {0x40, 0x40, 0x00, 0x06, 0xaa, 0x00};
        static const uint8_t m0[6] = {0x40, 0x40, 0x00, 0x06, 0x1d, 0x00};
        uint32_t n;
        link_up(detect, synack);
        pkn[0] = mk(pk[0], 0x40, 0xc1, 0x24, 1, m0, 6);
        step("teil1");
        rx(pk[0], 5);
        step("teil2");
        rx(pk[0] + 5, 5);
        step("teil3");
        rx(pk[0] + 10, (uint16_t)(pkn[0] - 10));
        step("ack25");
        ack(0xc1, 0x25);
        n = mk(pk[1], 0x40, 0xc2, 0x25, 1, m2, 6);
        n += mk(pk[1] + n, 0x40, 0xc3, 0x25, 1, m3, 6);
        step("doppelt");
        rx(pk[1], (uint16_t)n);
    } else if (is("fehler")) {
        static const uint8_t m0[6] = {0x40, 0x40, 0x00, 0x06, 0x1d, 0x00};
        static const uint8_t m7[6] = {0x40, 0x40, 0x00, 0x07, 0x1d, 0x00};
        link_up(detect, synack);
        pkn[0] = mk(pk[0], 0x40, 0xc1, 0x24, 1, m0, 6);
        pk[0][15] ^= 1;
        step("nutzsumme");
        rx(pk[0], (uint16_t)pkn[0]);
        pkn[0] = mk(pk[0], 0x40, 0xc1, 0x24, 1, m0, 6);
        pk[0][8] ^= 1;
        step("kopfsumme");
        rx(pk[0], (uint16_t)pkn[0]);
        mk(pk[0], 0x40, 0xc1, 0x24, 1, 0, 0);
        pk[0][2] = 0x05, pk[0][3] = 0x00, pk[0][8] = (uint8_t)(pk[0][8] - 0x05 + 0x09);
        step("laenge");
        rx(pk[0], 9);
        mk(pk[0], 0x40, 0xc1, 0x24, 1, 0, 0);
        pk[0][3] = 0x08, pk[0][8] = (uint8_t)(pk[0][8] + 1);
        step("laenge8");
        rx(pk[0], 9);
        step("sitzung");
        ctl(0xc1, 0x24, 2, 0x1d00);
        step("folge");
        ctl(0xc5, 0x24, 1, 0x1d00);
        pkn[0] = mk(pk[0], 0x40, 0xc2, 0x24, 1, m7, 6);
        step("steuer");
        rx(pk[0], (uint16_t)pkn[0]);
        step("gut");
        ctl(0xc3, 0x24, 1, 0x1d00);
        pkn[0] = mk(pk[0], 0x50, 0xc4, 0x25, 0, 0, 0);
        step("rst");
        rx(pk[0], (uint16_t)pkn[0]);
        step("nachrst");
        ctl(0xc4, 0x25, 1, 0x1d00);
        step("t3000");
        tick(3000);
    } else if (is("fluss")) {
        link_up(detect, synack);
        step("stopp");
        hifmsg2(0x6302, 0, 1);
        step("s1");
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("t3000");
        tick(3000);
        step("andere");
        hifmsg2(0x6302, 1, 0);
        step("weiter");
        hifmsg2(0x6302, 0, 0);
    } else if (is("teile")) {

        link_up_manuell(detect, synack);
        step("s1");
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("t10");
        tick(10);
        step("cfm1");
        cfm();
        step("stopp");
        hifmsg2(0x6302, 0, 1);
        step("cfm2");
        cfm();
        step("weiter");
        hifmsg2(0x6302, 0, 0);
        for (int k = 3; k <= 7; k++) {
            char s[16];
            snprintf(s, sizeof s, "cfm%d", k);
            step(s);
            cfm();
        }
        step("t20");
        tick(20);
    } else if (is("mitten")) {
        link_up_manuell(detect, synack);
        step("s1");
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("cfm1");
        cfm();
        step("trennen");
        disconnected(A, 1, 0);
        step("spaet");
        cfm();
        step("t10");
        tick(10);
        step("neu");
        connected(A, 0, 1, 0);
        step("neudetect");
        cfm();
        rx(detect, 6);
        step("neusynack");
        cfm();
        rx(synack, 29);
        step("neus1");
        cfm();
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("neucfm");
        for (int k = 0; k < 7; k++)
            cfm();
    } else if (is("warten")) {

        connected(A, 0, 1, 0);
        step("detect");
        rx(detect, 6);
        step("t1999");
        tick(1999);
        step("t2");
        tick(2);
        step("spaet");
        cfm();
        rx(synack, 29);
        tick(3000);
    } else if (is("chip")) {

        static const uint8_t chal1[20] = {0x10, 0x21, 0x32, 0x43, 0x54, 0x65, 0x76, 0x87, 0x98, 0xa9,
                                          0xba, 0xcb, 0xdc, 0xed, 0xfe, 0x0f, 0x1e, 0x2d, 0x3c, 0x4b};
        static const uint8_t chal2[20] = {0x5a, 0x69, 0x78, 0x87, 0x96, 0xa5, 0xb4, 0xc3, 0xd2, 0xe1,
                                          0xf0, 0x01, 0x12, 0x23, 0x34, 0x45, 0x56, 0x67, 0x78, 0x89};
        link_up(detect, synack);
        ctl(0xc1, 0x24, 1, 0x1d00);
        ack(0xc1, 0x25);
        ctl(0xc2, 0x25, 1, 0x1d02);
        step("auth");
        ctl(0xc3, 0x25, 1, 0xaa00);
        step("t100");
        tick(100);
        step("cfm");
        hifmsg2(0x6200, 0, 0);
        step("ack26");
        ack(0xc3, 0x26);
        step("chal19");
        ctlp(0xc4, 0x26, 1, 0xaa02, chal1, 19);
        step("chal");
        ctlp(0xc5, 0x26, 1, 0xaa02, chal1, 20);
        step("t100b");
        tick(100);
        step("t450b");
        tick(450);
        step("ack27");
        ack(0xc5, 0x27);
        step("ok");
        ctl(0xc6, 0x27, 1, 0xaa05);
        step("auth2");
        ctl(0xc7, 0x27, 1, 0xaa00);
        step("auth2t1000");
        tick(1000);
        step("chal2");
        ctlp(0xc8, 0x27, 1, 0xaa02, chal2, 20);
        step("chal2t600");
        tick(600);
        step("ack28");
        ack(0xc8, 0x28);
        step("chal3");
        ctlp(0xc9, 0x28, 1, 0xaa02, chal1, 20);
        step("chal3t1000");
        tick(1000);
        step("fail");
        ctl(0xca, 0x28, 1, 0xaa04);
        step("ende");
        disconnected(A, 1, 0);
        step("neu");
        connected(A, 0, 1, 0);
        rx(detect, 6);
        rx(synack, 29);
        ctl(0xc1, 0x24, 1, 0xaa00);
        step("neut1000");
        tick(1000);
    } else if (is("chipohne")) {

        static const uint8_t chal[20] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20};
        link_up(detect, synack);
        step("chal");
        ctlp(0xc1, 0x24, 1, 0xaa02, chal, 20);
        step("t1000");
        tick(1000);
    } else if (is("chipmehr")) {

        connected(A, 0, 2, 0);
        connected(A, 0, 1, 1);
        rx(detect, 6);
        rx(synack, 29);
        ctl(0xc1, 0x24, 1, 0xaa00);
        step("inst1t1000");
        tick(1000);
        disconnected(A, 1, 1);
        for (int k = 1; k <= 7; k++) {
            char s[16];
            snprintf(s, sizeof s, "s%d", k);
            step(s);
            connected(A, 0, 1, 0);
            rx(detect, 6);
            rx(synack, 29);
            ctl(0xc1, 0x24, 1, 0xaa00);
            snprintf(s, sizeof s, "s%dt1000", k);
            step(s);
            tick(1000);
            disconnected(A, 1, 0);
        }
    } else if (is("v7cecht")) {
        /* Synthetic replay of the message order observed after AA05 on 5 December. */
        static const uint8_t chal[20] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20};
        static const uint8_t uuid[16] = {0};
        static const uint8_t zeit[8] = {0};
        static const uint8_t de[3] = {'d', 'e', 0};
        static const uint8_t one[1] = {1};
        static const uint8_t name[7] = {'i', 'P', 'h', 'o', 'n', 'e', 0};
        link_up(detect, synack);
        ctl(0xc1, 0x24, 1, 0x1d00);
        ack(0xc1, 0x25);
        ctl(0xc2, 0x25, 1, 0x1d02);
        ctl(0xc3, 0x25, 1, 0xaa00);
        ack(0xc3, 0x26);
        ctlp(0xc4, 0x26, 1, 0xaa02, chal, 20);
        ack(0xc4, 0x27);
        step("ok");
        ctl(0xc5, 0x27, 1, 0xaa05);
        step("uuid");
        ctlp(0xc6, 0x27, 1, 0x4e0c, uuid, 16);
        step("frage");
        ctl(0xc7, 0x28, 1, 0x5702);
        step("zeit");
        ctlp(0xc8, 0x28, 1, 0x4e0b, zeit, 8);
        step("sprache");
        ctlp(0xc9, 0x29, 1, 0x4e0a, de, 3);
        step("status");
        ctlp(0xca, 0x29, 1, 0x4e0d, one, 1);
        step("name");
        ctlp(0xcb, 0x2a, 1, 0x4e09, name, 7);
        step("frage2");
        ctl(0xcc, 0x2a, 1, 0x5702);
        step("ack2b");
        ack(0xcc, 0x2b);
        step("t3000");
        tick(3000);
        step("ende");
        disconnected(A, 1, 0);
    } else if (is("v7c")) {

        static const uint8_t chal[20] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20};
        static const uint8_t one[1] = {1};
        static const uint8_t addr6[6] = {0x02, 0x00, 0x5e, 0x77, 0x88, 0x99};
        link_up(detect, synack);
        ctl(0xc1, 0x24, 1, 0x1d00);
        ack(0xc1, 0x25);
        ctl(0xc2, 0x25, 1, 0x1d02);
        ctl(0xc3, 0x25, 1, 0xaa00);
        hifmsg2(0x6200, 0, 0);
        ack(0xc3, 0x26);
        ctlp(0xc4, 0x26, 1, 0xaa02, chal, 20);
        tick(600);
        step("ack27");
        ack(0xc4, 0x27);
        step("ok");
        ctl(0xc5, 0x27, 1, 0xaa05);
        step("frage");
        ctl(0xc6, 0x27, 1, 0x5702);
        step("ack28");
        ack(0xc6, 0x28);
        step("ack29");
        ack(0xc6, 0x29);
        step("ack2a");
        ack(0xc6, 0x2a);
        step("status");
        ctlp(0xc7, 0x2a, 1, 0x4e0d, one, 1);
        step("transport");
        ctlp(0xc8, 0x2a, 1, 0x4e0e, addr6, 6);
        step("ack2b");
        ack(0xc8, 0x2b);
        step("frage2");
        ctl(0xc9, 0x2b, 1, 0x5702);
        step("ack2c");
        ack(0xc9, 0x2c);
        step("frage3");
        ctl(0xca, 0x2c, 1, 0x5702);
        step("t3000");
        tick(3000);
        step("ende");
        disconnected(A, 1, 0);
    } else if (is("v7ckurz")) {

        link_up(detect, synack);
        step("ok");
        ctl(0xc1, 0x24, 1, 0xaa05);
        step("frage");
        ctl(0xc2, 0x24, 1, 0x5702);
        step("t3000");
        tick(3000);
    } else if (is("txfehler")) {
        link_up(detect, synack);
        step("fehler");
        hifmsg2(0x6200, 0, 2);
        step("s1");
        ctl(0xc1, 0x24, 1, 0x1d00);
        step("t3000");
        tick(3000);
    } else if (is("trennenohne")) {
        connected(A, 0, 2, 0);
        step("trennen");
        wcp_disconnect(&dm_obj, 0x23, 0);
    } else {
        printf("TEST FAIL unknown scenario\n");
        return 2;
    }
    if (modul_abgelehnt)
        printf("EV module rejected=%u\n", modul_abgelehnt);
    printf("TEST end\n");
    return 0;
}
