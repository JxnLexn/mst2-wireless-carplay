/* Phase V7c-1 Wi-Fi handoff after serialized Bluetooth MFi authentication for P0254T.
 * Reconstructed from the retained historical prototype. The HIF interface
 * and registration pattern adapt MIB STD2 WirelessBridge (Copyright (c) 2026
 * MIB STD2 WirelessBridge contributors, MIT); see
 * ../../third_party/mib-std2-wirelessbridge-LICENSE. Original additions are
 * covered by this repository's license.
 * Certificate and signature come from the unit at runtime and are sent
 * only to the paired phone during the probe; they are not embedded here.
 */
#define WAA_ROLE_WA
#include <stdint.h>
#include <stddef.h>
#include "hif.h"

#ifndef WCP_MODE
#error "Set WCP_MODE to 1 (probe) or 2 (restore)"
#endif

#ifndef WCP_V7C
#define WCP_V7C 0
#endif

#define SCHEMA_DATA "17, 13 data"
#define OPC_APP_INIT 0x0401u
#define OPC_CONNECTED 0x0407u
#define OPC_DISCONNECTED 0x0409u
#define OPC_UUID_SET 0x6205u
#define OPC_SPP_TX 0x6200u
#define OPC_SPP_RX 0x6300u
#define OPC_SPP_FLOW 0x6302u
#define OPC_SPP_6301 0x6301u
#define FUNCTION_SPP 1u
#define FUNCTION_HFP 2u
#define FUNCTION_MSG 0x400u
#define OUT_MAX 3u
#define OUT_GAP_MS 20000u
#define RETRY_MS 700u
#define SYN_RETRY_MS 2000u
#if WCP_V7C
#define MAX_SENDS 80u
#else
#define MAX_SENDS 40u
#endif
#define TRACE_MAX 300u
#define SYN_PSN 0x24u
#define DATA_RETRY_MS 2000u
#define DATA_TRIES 3u
#define ID_MAX 2u
#define RX_MAX 1024u
#define PKT_MAX 1344u
#ifndef TX_CHUNK
#define TX_CHUNK 667u
#endif
#define TX_WAIT_MS 2000u
#define PUMP_BATCH 4u
#define CFG_FIELD 64u
#define CFG_LINE 160u
#define CFG_READ_MAX 65536u
#define CFG_PATH "/tsd/etc/sal/carplay/iap2.cfg"
#define CTRL_SYN 0x80u
#define CTRL_ACK 0x40u
#define CTRL_RST 0x10u
enum { STAGE_DETECT = 0, STAGE_SYN = 1, STAGE_LINK = 2 };
enum { DATA_NONE = 0, DATA_SEND = 1, DATA_WAIT = 2 };
enum { RES_NONE = 0, RES_ACCEPTED = 1, RES_REJECTED = 2 };

enum { UUID_16 = 1, UUID_128 = 3 };

#if WCP_MODE == 2
static const uint8_t SPP_1101[2] = {0x11, 0x01};
#endif
#if WCP_MODE == 1
static const uint8_t IAP2_DETECT[6] = {0xff, 0x55, 0x02, 0x00, 0xee, 0x10};

static const uint8_t IAP2_SYN[29] = {0xff, 0x5a, 0x00, 0x1d, 0x80, 0x24, 0x00, 0x00, 0xe6,
                                     0x01, 0x01, 0x10, 0x00, 0x07, 0xd0, 0x00, 0x16, 0x1e,
                                     0x01, 0x01, 0x00, 0x02, 0x02, 0x01, 0x01, 0x03, 0x02,
                                     0x01, 0xd5};

static const uint8_t MSG_SENT[10] = {0x4e, 0x01, 0x4e, 0x03, 0x4e, 0x05, 0x57, 0x00, 0x57, 0x03};
#if WCP_V7C

static const uint8_t MSG_RECV[18] = {0x4e, 0x09, 0x4e, 0x0a, 0x4e, 0x0b, 0x4e, 0x0c,
                                     0x4e, 0x0d, 0x4e, 0x04, 0x57, 0x01, 0x57, 0x02, 0x4e, 0x0e};
#else
static const uint8_t MSG_RECV[16] = {0x4e, 0x09, 0x4e, 0x0a, 0x4e, 0x0b, 0x4e, 0x0c,
                                     0x4e, 0x0d, 0x4e, 0x04, 0x57, 0x01, 0x57, 0x02};
#endif
#endif

static void *g_handler;
#if WCP_MODE == 2
static uint32_t g_uuid_sent;
#endif
static uint32_t g_in_rx;
#if WCP_MODE == 1
static uint32_t g_connected;
static uint32_t g_instance;
static uint32_t g_rx_parts;
static uint32_t g_rx_bytes;
static uint32_t g_sends;
static uint32_t g_cap_logged;
static uint32_t g_last_ms;
static uint32_t g_trace_left;
static uint32_t g_trace_no;

static uint8_t g_hfp_addr[6];
static uint32_t g_hfp_up;
static uint32_t g_out_count;
static uint32_t g_out_ms;
static uint32_t g_out_pending;
static uint32_t g_stage;
static uint32_t g_syn_now;
static uint32_t g_ack_pending;
static uint32_t g_my_psn, g_peer_psn;
static uint32_t g_flow, g_tx_error, g_stop;

static uint32_t g_tx_wait, g_tx_wait_ms;
static uint8_t g_rx[RX_MAX];
static uint32_t g_rx_len;
static uint8_t g_out[PKT_MAX];
static uint32_t g_out_len, g_out_off;
static uint8_t g_data[PKT_MAX];
static uint32_t g_data_len, g_data_state, g_data_tries, g_data_ms;
static uint32_t g_ident_sent, g_result, g_auth_req, g_start_ident;
static uint32_t g_rx_bad, g_rx_dup, g_rx_order, g_rx_other;

static uint8_t g_ident[PKT_MAX - 10];
static uint32_t g_ident_len;
#endif

static uint32_t opcode_of(void *hl, const uint8_t *buf, uint32_t len, uint32_t *offset) {
    uint32_t prefix = (*(const volatile uint8_t *)((const char *)hl + WA_ASIP_PREFIX)) ? 3u : 0u;
    if (!buf || len < prefix + 4u)
        return 0;
    *offset = prefix;
    return (uint32_t)buf[prefix] | ((uint32_t)buf[prefix + 1] << 8);
}

#if WCP_MODE == 1
static void hex(char *out, const uint8_t *p, uint32_t n) {
    static const char digits[] = "0123456789abcdef";
    uint32_t i;
    for (i = 0; i < n; i++) {
        out[2 * i] = digits[p[i] >> 4];
        out[2 * i + 1] = digits[p[i] & 15];
    }
    out[2 * n] = 0;
}

static void cpy(uint8_t *d, const uint8_t *s, uint32_t n) {
    volatile uint8_t *vd = d;
    const volatile uint8_t *vs = s;
    while (n--)
        *vd++ = *vs++;
}

static uint32_t sum8(const uint8_t *p, uint32_t n) {
    uint32_t s = 0;
    while (n--)
        s += *p++;
    return s & 0xffu;
}
#endif

#if WCP_MODE == 2

static void send_uuid_set(void *hl, uint32_t service_type, const uint8_t *uuid, uint32_t uuid_len) {
    uint8_t block[20];
    uint8_t inst = 0;
    uint16_t blob_len;
    uint32_t n = 0, i;
    block[n++] = UUID_16;
    block[n++] = SPP_1101[0];
    block[n++] = SPP_1101[1];
    block[n++] = (uint8_t)service_type;
    for (i = 0; i < uuid_len; i++)
        block[n++] = uuid[i];
    blob_len = (uint16_t)n;
    struct hif_param sp[3] = {{&inst, 1, 0}, {&blob_len, 2, 0}, {block, (uint16_t)n, 0}};
    BuildAndQueueMessage(hl, OPC_UUID_SET, 3u, sp, 0);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: 0x6205 sent, service UUID type=%u, block=%u bytes\n",
        service_type, n);
}

static void uuid_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *p0 = pa_byte(node, count, 0), *p1 = pa_byte(node, count, 1);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: 0x6205 response instance=%d status=%d (0=OK)\n",
        p0 ? p0[0] : -1, p1 ? p1[0] : -1);
}
#endif

#if WCP_MODE == 1

enum { SEC_NONE, SEC_ACC, SEC_BT, SEC_WIFI, SEC_OTHER };
enum {
    F_NAME, F_MODEL, F_MANUF, F_SERIAL, F_FW, F_HW, F_CURLANG, F_SUPLANG,
    F_BT_ENABLE, F_BT_ID, F_BT_NAME, F_BT_MAC, F_WIFI_ENABLE, F_WIFI_CARPLAY, F_WIFI_ID, F_WIFI_NAME, F_N,
#if WCP_V7C
    F_WIFI_SSID = F_N, F_WIFI_PASS, F_WIFI_SEC, F_WIFI_CHAN, F_ALL
#else
    F_ALL = F_N
#endif
};
static char g_cfg[F_ALL][CFG_FIELD];
static uint32_t g_cfg_len[F_ALL];
static uint32_t g_cfg_sec, g_cfg_bytes, g_cfg_skipped, g_cfg_toolong;

__attribute__((noinline)) static int eq(const char *a, uint32_t n, const char *lit) {
    uint32_t i;
    for (i = 0; i < n; i++)
        if (!lit[i] || a[i] != lit[i])
            return 0;
    return lit[n] == 0;
}

static int field_of(const char *k, uint32_t n) {
    if (g_cfg_sec == SEC_ACC) {
        if (eq(k, n, "name")) return F_NAME;
        if (eq(k, n, "model")) return F_MODEL;
        if (eq(k, n, "manufacturer")) return F_MANUF;
        if (eq(k, n, "serial")) return F_SERIAL;
        if (eq(k, n, "firmware_version")) return F_FW;
        if (eq(k, n, "hardware_version")) return F_HW;
        if (eq(k, n, "current_language")) return F_CURLANG;
        if (eq(k, n, "supported_languages")) return F_SUPLANG;
    } else if (g_cfg_sec == SEC_BT) {
        if (eq(k, n, "enable")) return F_BT_ENABLE;
        if (eq(k, n, "id")) return F_BT_ID;
        if (eq(k, n, "name")) return F_BT_NAME;
        if (eq(k, n, "mac")) return F_BT_MAC;
    } else if (g_cfg_sec == SEC_WIFI) {
        if (eq(k, n, "enable")) return F_WIFI_ENABLE;
        if (eq(k, n, "carplay")) return F_WIFI_CARPLAY;
        if (eq(k, n, "id")) return F_WIFI_ID;
        if (eq(k, n, "name")) return F_WIFI_NAME;
#if WCP_V7C
        if (eq(k, n, "SSID")) return F_WIFI_SSID;
        if (eq(k, n, "Passphrase")) return F_WIFI_PASS;
        if (eq(k, n, "SecurityType")) return F_WIFI_SEC;
        if (eq(k, n, "Channel")) return F_WIFI_CHAN;
#endif
    }
    return -1;
}

static int blank(char c) { return c == ' ' || c == '\t' || c == '\r'; }

static void cfg_line(const char *s, uint32_t n) {
    uint32_t i = 0, e, k, v;
    int f;
    while (i < n && blank(s[i]))
        i++;
    while (n > i && blank(s[n - 1]))
        n--;
    if (i >= n || s[i] == ';' || s[i] == '#')
        return;
    if (s[i] == '[') {
        for (e = i + 1; e < n && s[e] != ']'; e++)
            ;
        if (e >= n)
            g_cfg_sec = SEC_OTHER;
        else if (eq(s + i + 1, e - i - 1, "accessory"))
            g_cfg_sec = SEC_ACC;
        else if (eq(s + i + 1, e - i - 1, "bluetooth"))
            g_cfg_sec = SEC_BT;
        else if (eq(s + i + 1, e - i - 1, "WiFi"))
            g_cfg_sec = SEC_WIFI;
        else
            g_cfg_sec = SEC_OTHER;
        return;
    }
    for (e = i; e < n && s[e] != '='; e++)
        ;
    if (e >= n)
        return;
    for (k = e; k > i && blank(s[k - 1]); k--)
        ;
    for (v = e + 1; v < n && blank(s[v]); v++)
        ;
    if ((f = field_of(s + i, k - i)) < 0)
        return;
    if (n - v >= CFG_FIELD) {
        g_cfg_len[f] = 0;
        g_cfg_toolong++;
        return;
    }
    cpy((uint8_t *)g_cfg[f], (const uint8_t *)s + v, n - v);
    g_cfg[f][n - v] = 0;
    g_cfg_len[f] = n - v;
}

typedef int (*open_fn)(const char *, int);
typedef int (*read_fn)(int, void *, uint32_t);
typedef int (*close_fn)(int);
static char g_line[CFG_LINE];
static uint8_t g_chunk[256];

__attribute__((noinline)) static uint32_t load_cfg(void) {
    uint32_t ln = 0, skip = 0, i, err = 0;
    int fd = ((open_fn)WA_OPEN)(CFG_PATH, 0 ), r;
    if (fd < 0)
        return 1;
    while ((r = ((read_fn)WA_READ)(fd, g_chunk, sizeof(g_chunk))) > 0) {
        if (g_cfg_bytes + (uint32_t)r > CFG_READ_MAX) {
            err = 2;
            break;
        }
        g_cfg_bytes += (uint32_t)r;
        for (i = 0; i < (uint32_t)r; i++) {
            char c = (char)g_chunk[i];
            if (c == '\n') {
                if (!skip)
                    cfg_line(g_line, ln);
                ln = skip = 0;
            } else if (skip) {
            } else if (ln < CFG_LINE) {
                g_line[ln++] = c;
            } else {
                skip = 1;
                g_cfg_skipped++;
            }
        }
    }
    if (!err && ln && !skip)
        cfg_line(g_line, ln);
    ((close_fn)WA_CLOSE)(fd);
    return err;
}

static int parse_u16(const char *s, uint32_t n, uint32_t *out) {
    uint32_t v = 0, i;
    if (!n || n > 5)
        return 0;
    for (i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9')
            return 0;
        v = v * 10u + (uint32_t)(s[i] - '0');
    }
    if (v > 0xffffu)
        return 0;
    *out = v;
    return 1;
}

static int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int parse_mac(const char *s, uint32_t n, uint8_t *out) {
    uint32_t i;
    int hi, lo;
    if (n != 17)
        return 0;
    for (i = 0; i < 6; i++) {
        if ((hi = nibble(s[3 * i])) < 0 || (lo = nibble(s[3 * i + 1])) < 0 || (i < 5 && s[3 * i + 2] != ':'))
            return 0;
        out[i] = (uint8_t)(hi << 4 | lo);
    }
    return 1;
}

static uint32_t w_n, w_err;
static void w8(uint32_t v) {
    if (w_n < sizeof(g_ident))
        g_ident[w_n++] = (uint8_t)v;
    else
        w_err = 1;
}
static void w16(uint32_t v) {
    w8(v >> 8);
    w8(v);
}
static uint32_t p_begin(uint32_t id) {
    uint32_t at = w_n;
    w16(0);
    w16(id);
    return at;
}
static void p_end(uint32_t at) {
    if (!w_err) {
        g_ident[at] = (uint8_t)((w_n - at) >> 8);
        g_ident[at + 1] = (uint8_t)(w_n - at);
    }
}
__attribute__((noinline)) static void p_bytes(uint32_t id, const uint8_t *p, uint32_t n) {
    uint32_t at = p_begin(id), i;
    for (i = 0; i < n; i++)
        w8(p[i]);
    p_end(at);
}
static void p_str(uint32_t id, const char *s, uint32_t n) {
    uint32_t at = p_begin(id), i;
    for (i = 0; i < n; i++)
        w8((uint8_t)s[i]);
    w8(0);
    p_end(at);
}
static void p_none(uint32_t id) { p_end(p_begin(id)); }
static void p_cfg(uint32_t id, uint32_t f) { p_str(id, g_cfg[f], g_cfg_len[f]); }

static uint32_t build_ident(void) {
    static const uint8_t zero[2] = {0, 0};
    uint32_t missing = 0, f, bt_id = 0, wifi_id = 0, at, i, s, langs = 0;
    uint8_t mac[6], id2[2];
    for (f = 0; f < F_N; f++)
        if (!g_cfg_len[f] && f != F_WIFI_CARPLAY)
            missing |= 1u << f;
    if (!eq(g_cfg[F_BT_ENABLE], g_cfg_len[F_BT_ENABLE], "yes"))
        missing |= 1u << F_BT_ENABLE;
    if (!eq(g_cfg[F_WIFI_ENABLE], g_cfg_len[F_WIFI_ENABLE], "yes"))
        missing |= 1u << F_WIFI_ENABLE;
    if (!parse_u16(g_cfg[F_BT_ID], g_cfg_len[F_BT_ID], &bt_id))
        missing |= 1u << F_BT_ID;
    if (!parse_u16(g_cfg[F_WIFI_ID], g_cfg_len[F_WIFI_ID], &wifi_id))
        missing |= 1u << F_WIFI_ID;
    if (!parse_mac(g_cfg[F_BT_MAC], g_cfg_len[F_BT_MAC], mac))
        missing |= 1u << F_BT_MAC;
    if (missing)
        return missing;
    w_n = w_err = 0;
    w8(0x40), w8(0x40), w16(0), w16(0x1d01);
    p_cfg(0, F_NAME);
    p_cfg(1, F_MODEL);
    p_cfg(2, F_MANUF);
    p_cfg(3, F_SERIAL);
    p_cfg(4, F_FW);
    p_cfg(5, F_HW);
    p_bytes(6, MSG_SENT, sizeof(MSG_SENT));
    p_bytes(7, MSG_RECV, sizeof(MSG_RECV));
    p_bytes(8, zero, 1);
    p_bytes(9, zero, 2);
    p_cfg(12, F_CURLANG);
    for (i = 0, s = 0; i <= g_cfg_len[F_SUPLANG]; i++) {
        if (i == g_cfg_len[F_SUPLANG] || g_cfg[F_SUPLANG][i] == ',') {
            uint32_t a = s, b = i;
            while (a < b && blank(g_cfg[F_SUPLANG][a]))
                a++;
            while (b > a && blank(g_cfg[F_SUPLANG][b - 1]))
                b--;
            if (b > a) {
                p_str(13, g_cfg[F_SUPLANG] + a, b - a);
                langs++;
            }
            s = i + 1;
        }
    }
    at = p_begin(17);
    id2[0] = (uint8_t)(bt_id >> 8), id2[1] = (uint8_t)bt_id;
    p_bytes(0, id2, 2);
    p_cfg(1, F_BT_NAME);
    p_none(2);
    p_bytes(3, mac, 6);
    p_end(at);
    at = p_begin(24);
    id2[0] = (uint8_t)(wifi_id >> 8), id2[1] = (uint8_t)wifi_id;
    p_bytes(0, id2, 2);
    p_cfg(1, F_WIFI_NAME);
#if WCP_V7C
    p_none(2);
#endif
    if (eq(g_cfg[F_WIFI_CARPLAY], g_cfg_len[F_WIFI_CARPLAY], "yes"))
        p_none(4);
    p_end(at);
    if (!langs)
        return 1u << F_SUPLANG;
    if (w_err)
        return 1u << F_N;
    g_ident[2] = (uint8_t)(w_n >> 8);
    g_ident[3] = (uint8_t)w_n;
    g_ident_len = w_n;
    return 0;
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

static void spp_send(void *hl, const uint8_t *data, uint16_t len) {
    uint8_t inst = (uint8_t)g_instance;
    uint16_t len16 = len;
    struct hif_param sp[3] = {{&inst, 1, 0}, {&len16, 2, 0}, {data, len, 0}};
    BuildAndQueueMessage(hl, OPC_SPP_TX, 3u, sp, 0);
}

static void link_header(uint8_t *p, uint32_t len, uint32_t ctrl, uint32_t psn, uint32_t pan,
                        uint32_t sess) {
    p[0] = 0xff, p[1] = 0x5a, p[2] = (uint8_t)(len >> 8), p[3] = (uint8_t)len;
    p[4] = (uint8_t)ctrl, p[5] = (uint8_t)psn, p[6] = (uint8_t)pan, p[7] = (uint8_t)sess;
    p[8] = 0;
    p[8] = (uint8_t)(0x100u - sum8(p, 8));
}

static void pump(void *hl) {
    uint32_t n, batch = 0;
    if (g_tx_wait && !g_tx_error && now_ms() - g_tx_wait_ms >= TX_WAIT_MS) {
        g_tx_error = 1;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: no TX confirmation after %u ms; stopping transmission\n", TX_WAIT_MS);
    }
    while (g_out_off < g_out_len && !g_flow && !g_tx_error && !g_tx_wait && batch++ < PUMP_BATCH) {
        if (g_sends >= MAX_SENDS) {
            if (!g_cap_logged)
                Log(hl, WAA_LOG_LEVEL, "WCP_BT: send limit %u reached; stopping\n", MAX_SENDS);
            g_cap_logged = 1;
            return;
        }
        n = g_out_len - g_out_off;
        if (n > TX_CHUNK)
            n = TX_CHUNK;
        g_sends++;
        g_tx_wait = 1;
        g_tx_wait_ms = now_ms();
        spp_send(hl, g_out + g_out_off, (uint16_t)n);
        if (n < g_out_len)
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: TX #%u chunk %u+%u/%u\n", g_sends, g_out_off, n, g_out_len);
        g_out_off += n;
    }
}

static void start_out(void *hl, const uint8_t *p, uint32_t n, const char *what) {
    if (n > PKT_MAX)
        return;
    cpy(g_out, p, n);
    g_out_len = n;
    g_out_off = 0;
    g_last_ms = now_ms();
    if (n >= 9 && p[1] == 0x5a)
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: TX %s (%u bytes) ctrl=0x%02x psn=0x%02x pan=0x%02x session=%u t=%u\n",
            what, n, p[4], p[5], p[6], p[7], g_last_ms);
    else
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: TX %s (%u bytes) t=%u\n", what, n, g_last_ms);
    pump(hl);
}

static void make_data(const uint8_t *msg, uint32_t n) {
    g_my_psn = (g_my_psn + 1u) & 0xffu;
    g_data_len = n + 10u;
    link_header(g_data, g_data_len, CTRL_ACK, g_my_psn, g_peer_psn, 1);
    cpy(g_data + 9, msg, n);
    g_data[9 + n] = (uint8_t)(0x100u - sum8(msg, n));
    g_data_state = DATA_SEND;
    g_data_tries = 0;
}

static void retry_tick(void *hl) {
    uint32_t now;
    uint8_t ack[9];
    if (!g_connected || g_tx_error || g_stop)
        return;
    if (g_out_off < g_out_len) {
        pump(hl);
        return;
    }
    if (g_flow)
        return;
    now = now_ms();
    if (g_data_state == DATA_WAIT && now - g_data_ms >= DATA_RETRY_MS) {
        if (g_data_tries >= DATA_TRIES) {
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: packet psn=0x%02x unacknowledged after %u sends; stopping\n",
                g_data[5], g_data_tries);
            g_data_state = DATA_NONE;
        } else {
            g_data_state = DATA_SEND;
        }
    }
    if (g_data_state == DATA_SEND) {

        link_header(g_data, g_data_len, CTRL_ACK, g_data[5], g_peer_psn, 1);
        g_data_tries++;
        g_data_ms = now;
        g_data_state = DATA_WAIT;
        g_ack_pending = 0;
        start_out(hl, g_data, g_data_len, g_data_tries == 1 ? "Daten" : "Daten (Wiederholung)");
    } else if (g_ack_pending) {
        g_ack_pending = 0;
        link_header(ack, 9, CTRL_ACK, g_my_psn, g_peer_psn, 0);
        start_out(hl, ack, 9, "link ACK");
    } else if (g_syn_now) {
        g_syn_now = 0;
        start_out(hl, IAP2_SYN, sizeof(IAP2_SYN), "link SYN");
    } else if (g_stage == STAGE_DETECT && now - g_last_ms >= RETRY_MS) {
        start_out(hl, IAP2_DETECT, sizeof(IAP2_DETECT), "iAP2 detection");
    } else if (g_stage == STAGE_SYN && now - g_last_ms >= SYN_RETRY_MS) {
        start_out(hl, IAP2_SYN, sizeof(IAP2_SYN), "link SYN");
    }
}

#define CHIP_PATH "/dev/i2c99"
#define CHIP_ADDR 0x11u
#define I2C_FMT_7BIT 2u
#define DCMD_I2C_SEND 0x80100505u
#define DCMD_I2C_SENDRECV 0xC0140507u
#define DCMD_I2C_LOCK 0x508u
#define DCMD_I2C_UNLOCK 0x509u
#define DCMD_I2C_SET_BUS_SPEED 0x80040502u
#define CHIP_SPEED 50000u
#define CHIP_PROBE_TRIES 20u
#define CHIP_JOBS 6u
#define SIGN_MAX 2u
#define CHIP_BUDGET_MS 3000u
#define CHIP_DELAY_MS 500u
#define CHIP_PAUSE_US 5000u
#define CHIP_TRIES 200u
#define CHIP_PAGE 128u
#define CHIP_CERT_MAX 1280u
#define CHIP_SIG_MAX 128u
#define CHAL_LEN 20u
#define CHIP_STATUS_OK 0x10u
enum { JOB_NONE = 0, JOB_CERT = 1, JOB_SIGN = 2 };
static const uint8_t CHIP_START[1] = {0x01};

#define I2C_SEND_HDR 16u
#define I2C_SR_HDR 20u
static union {
    uint32_t w[5];
    uint8_t b[I2C_SR_HDR + CHIP_PAGE + 32];
} g_i2c;
static uint8_t g_cert[CHIP_CERT_MAX];
static uint8_t g_sig[CHIP_SIG_MAX];
static uint8_t g_chal[2 + CHAL_LEN];
static uint8_t g_msg[PKT_MAX - 10];
static uint32_t g_cert_len, g_sig_len;
static uint32_t g_job, g_job_ms, g_job_cfm, g_jobs;
static uint32_t g_cert_sess, g_cert_sent, g_sign_sess, g_sig_sent, g_chal_req, g_auth_res;
static uint32_t g_try_max = CHIP_TRIES;
typedef int (*devctl_fn)(int, int, void *, uint32_t, int *);
struct wcp_timeval {
    int32_t sec, usec;
};
typedef int (*select_fn)(int, void *, void *, void *, struct wcp_timeval *);

static void chip_pause(void) {
    struct wcp_timeval tv = {0, CHIP_PAUSE_US};
    ((select_fn)WA_SELECT)(0, 0, 0, 0, &tv);
}

static int chip_xfer(int fd, uint32_t len, uint32_t reg, uint32_t rlen, uint32_t t0, uint32_t *tries) {
    int r = -1;
    uint32_t k;
    for (k = 0; k < g_try_max; k++) {
        g_i2c.w[0] = CHIP_ADDR, g_i2c.w[1] = I2C_FMT_7BIT;
        if (rlen) {
            g_i2c.w[2] = 1, g_i2c.w[3] = rlen, g_i2c.w[4] = 1;
            g_i2c.b[I2C_SR_HDR] = (uint8_t)reg;
        } else {
            g_i2c.w[2] = len, g_i2c.w[3] = 1;
        }
        (*tries)++;
        r = rlen ? ((devctl_fn)WA_DEVCTL)(fd, (int)DCMD_I2C_SENDRECV, &g_i2c, I2C_SR_HDR + rlen, 0)
                 : ((devctl_fn)WA_DEVCTL)(fd, (int)DCMD_I2C_SEND, &g_i2c, I2C_SEND_HDR + len, 0);
        if (r == 0)
            return 0;
        if (now_ms() - t0 >= CHIP_BUDGET_MS)
            break;
        chip_pause();
    }
    return r ? r : -1;
}

__attribute__((noinline)) static int chip_read(int fd, uint32_t reg, uint8_t *dst, uint32_t n, uint32_t t0, uint32_t *tries) {
    int r;
    if ((r = chip_xfer(fd, 0, reg, n, t0, tries)) != 0)
        return r;
    cpy(dst, g_i2c.b + I2C_SR_HDR, n);
    return 0;
}

__attribute__((noinline)) static int chip_read_long(int fd, uint32_t reg, uint8_t *dst, uint32_t n, uint32_t t0, uint32_t *tries) {
    uint32_t off, k;
    int r = 0;
    for (off = 0, k = 0; off < n && !r; off += CHIP_PAGE, k++)
        r = chip_read(fd, reg + k, dst + off, n - off < CHIP_PAGE ? n - off : CHIP_PAGE, t0, tries);
    return r;
}

__attribute__((noinline)) static int chip_write(int fd, uint32_t reg, const uint8_t *src, uint32_t n, uint32_t t0, uint32_t *tries) {
    g_i2c.b[I2C_SEND_HDR] = (uint8_t)reg;
    cpy(g_i2c.b + I2C_SEND_HDR + 1, src, n);
    return chip_xfer(fd, 1 + n, 0, 0, t0, tries);
}

static uint32_t fnv1a(const uint8_t *p, uint32_t n) {
    uint32_t h = 0x811c9dc5u;
    while (n--)
        h = (h ^ *p++) * 0x01000193u;
    return h;
}

static void step_log(void *hl, uint32_t no, uint32_t reg, int r, uint32_t tries, uint32_t ts) {
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip step %u register 0x%02x: result %d, attempts %u, %u ms\n", no, reg,
        r, tries, now_ms() - ts);
}

__attribute__((noinline)) static uint32_t chip_cert(void *hl, int fd, uint32_t run, uint32_t takt) {
    uint32_t t0 = now_ms(), ts, tries, bad = 0, sum = 0;
    uint8_t tmp[4] = {0, 0, 0, 0}, ver[4] = {0, 0, 0, 0};
    char vhex[9];
    int r;
    g_cert_len = 0;
    ts = now_ms(), tries = 0;
    r = chip_read(fd, 0x00, ver, 4, t0, &tries);
    step_log(hl, 1, 0x00, r, tries, ts);
    if (r)
        bad = 1;
    if (!bad) {
        ts = now_ms(), tries = 0;
        r = chip_read(fd, 0x30, tmp, 2, t0, &tries);
        step_log(hl, 2, 0x30, r, tries, ts);
        if (r)
            bad = 1;
        else if (!(g_cert_len = ((uint32_t)tmp[0] << 8) | tmp[1]) || g_cert_len > CHIP_CERT_MAX)
            bad = 2;
    }
    if (!bad) {
        ts = now_ms(), tries = 0;
        r = chip_read_long(fd, 0x31, g_cert, g_cert_len, t0, &tries);
        step_log(hl, 3, 0x31, r, tries, ts);
        if (r)
            bad = 1;
        else
            sum = fnv1a(g_cert, g_cert_len);
    }
    hex(vhex, ver, 4);
    Log(hl, WAA_LOG_LEVEL,
        "WCP_BT: chip #%u certificate %s (stop %u), clock %s, version %s, %u bytes FNV 0x%x, %u ms\n", run,
        bad ? "stopped" : "completed", bad, takt ? "50000 set" : "unchanged", vhex, g_cert_len, sum,
        now_ms() - t0);
    return bad;
}

__attribute__((noinline)) static uint32_t chip_sign(void *hl, int fd, uint32_t run, uint32_t takt) {
    uint32_t t0 = now_ms(), ts, tries, bad = 0;
    uint8_t tmp[2] = {0, 0}, status = 0;
    int r;
    g_sig_len = 0;
    ts = now_ms(), tries = 0;
    r = chip_write(fd, 0x20, g_chal, sizeof(g_chal), t0, &tries);
    step_log(hl, 1, 0x20, r, tries, ts);
    if (r)
        bad = 1;
    if (!bad) {
        ts = now_ms(), tries = 0;
        r = chip_write(fd, 0x10, CHIP_START, 1, t0, &tries);
        step_log(hl, 2, 0x10, r, tries, ts);
        if (r)
            bad = 1;
    }
    if (!bad) {
        ts = now_ms(), tries = 0;
        r = chip_read(fd, 0x10, &status, 1, t0, &tries);
        step_log(hl, 3, 0x10, r, tries, ts);
        if (r)
            bad = 1;
        else if (status != CHIP_STATUS_OK)
            bad = 3;
    }
    if (!bad) {
        ts = now_ms(), tries = 0;
        r = chip_read(fd, 0x11, tmp, 2, t0, &tries);
        step_log(hl, 4, 0x11, r, tries, ts);
        if (r)
            bad = 1;
        else if (!(g_sig_len = ((uint32_t)tmp[0] << 8) | tmp[1]) || g_sig_len > CHIP_SIG_MAX)
            bad = 2;
    }
    if (!bad) {
        ts = now_ms(), tries = 0;
        r = chip_read_long(fd, 0x12, g_sig, g_sig_len, t0, &tries);
        step_log(hl, 5, 0x12, r, tries, ts);
        if (r)
            bad = 1;
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip #%u signature %s (stop %u), clock %s, status 0x%02x, %u bytes, %u ms\n",
        run, bad ? "stopped" : "completed", bad, takt ? "50000 set" : "unchanged", status, g_sig_len,
        now_ms() - t0);
    return bad;
}

static uint32_t auth_msg(uint32_t id, const uint8_t *data, uint32_t n) {
    uint32_t len = 6u + 4u + n;
    g_msg[0] = 0x40, g_msg[1] = 0x40, g_msg[2] = (uint8_t)(len >> 8), g_msg[3] = (uint8_t)len;
    g_msg[4] = (uint8_t)(id >> 8), g_msg[5] = (uint8_t)id;
    g_msg[6] = (uint8_t)((n + 4u) >> 8), g_msg[7] = (uint8_t)(n + 4u), g_msg[8] = 0, g_msg[9] = 0;
    cpy(g_msg + 10, data, n);
    return len;
}

__attribute__((noinline)) static void chip_job(void *hl) {
    uint32_t t0 = now_ms(), tries = 0, speed = CHIP_SPEED, run, job = g_job, bad = 1, n;
    uint8_t v0 = 0;
    int fd, r, lk, ul, sp = 0;
    g_job = JOB_NONE;
    run = ++g_jobs;
    fd = ((open_fn)WA_OPEN)(CHIP_PATH, 2 );
    if (fd < 0) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip #%u: open failed (%d)\n", run, fd);
        return;
    }
    lk = ((devctl_fn)WA_DEVCTL)(fd, (int)DCMD_I2C_LOCK, 0, 0, 0);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip #%u (%s): LOCK %d after %u ms\n", run,
        job == JOB_CERT ? "certificate" : "signature", lk, now_ms() - t0);
    if (lk) {
        ((close_fn)WA_CLOSE)(fd);
        return;
    }
    g_try_max = CHIP_PROBE_TRIES;
    r = chip_read(fd, 0x00, &v0, 1, now_ms(), &tries);
    g_try_max = CHIP_TRIES;
    Log(hl, WAA_LOG_LEVEL,
        "WCP_BT: chip #%u: preflight register 0x00 (SENDRECV): result %d, value 0x%02x, attempts %u, %u ms\n",
        run, r, v0, tries, now_ms() - t0);
    if (r) {
        chip_pause();
        sp = ((devctl_fn)WA_DEVCTL)(fd, (int)DCMD_I2C_SET_BUS_SPEED, &speed, (uint32_t)sizeof(speed), 0);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip #%u: set bus speed %u Hz: %d\n", run, CHIP_SPEED, sp);
        chip_pause();
    }
    if (!sp)
        bad = job == JOB_CERT ? chip_cert(hl, fd, run, r != 0) : chip_sign(hl, fd, run, r != 0);
    ul = ((devctl_fn)WA_DEVCTL)(fd, (int)DCMD_I2C_UNLOCK, 0, 0, 0);
    ((close_fn)WA_CLOSE)(fd);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip #%u: UNLOCK %d, total %u ms\n", run, ul, now_ms() - t0);
    if (bad)
        return;
    if (!g_connected || g_stop || g_tx_error || g_data_state != DATA_NONE) {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: chip #%u: result not sent (session ended or own packet pending)\n", run);
        return;
    }
    if (job == JOB_CERT) {
        n = auth_msg(0xaa01, g_cert, g_cert_len);
        g_cert_sent = 1;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: send AuthenticationCertificate (0xAA01, %u bytes)\n", n);
    } else {
        n = auth_msg(0xaa03, g_sig, g_sig_len);
        g_sig_sent++;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: send AuthenticationResponse (0xAA03, %u bytes)\n", n);
    }
    make_data(g_msg, n);
    retry_tick(hl);
}

static uint32_t check_challenge(const uint8_t *p, uint32_t n) {
    uint32_t plen;
    if (n < 10)
        return 1;
    plen = ((uint32_t)p[6] << 8) | p[7];
    if (p[8] || p[9] || plen < 4 || 6u + plen > n)
        return 1;
    if (plen - 4u != CHAL_LEN)
        return plen - 4u + 1u;
    return 0;
}

#if WCP_V7C

#define WIFI_MAX 3u
enum { Q_4E01 = 1, Q_4E03 = 2, Q_5703 = 4 };
static uint32_t g_q, g_after_auth;
static uint32_t g_wifi_ok, g_wifi_sec, g_wifi_chan, g_bt_comp;
static uint32_t g_n4e01, g_n4e03, g_n5702, g_n5703, g_n4e0e, g_n4e0d, g_4e0d;

static uint32_t wifi_prepare(void) {
    uint32_t miss = 0, v = 0;
    const char *t = g_cfg[F_WIFI_SEC];
    uint32_t tn = g_cfg_len[F_WIFI_SEC];
    if (!g_cfg_len[F_WIFI_SSID] || g_cfg_len[F_WIFI_SSID] > 32u)
        miss |= 1;
    if (eq(t, tn, "None") || eq(t, tn, "0"))
        g_wifi_sec = 0;
    else if (eq(t, tn, "WEP") || eq(t, tn, "1"))
        g_wifi_sec = 1;
    else if (eq(t, tn, "WPA") || eq(t, tn, "WPA2") || eq(t, tn, "WPA2 Personal") || eq(t, tn, "2"))
        g_wifi_sec = 2;
    else
        miss |= 4;
    if (!(miss & 4) && g_wifi_sec && !g_cfg_len[F_WIFI_PASS])
        miss |= 2;
    if (!parse_u16(g_cfg[F_WIFI_CHAN], g_cfg_len[F_WIFI_CHAN], &v) || v < 1u || v > 14u)
        miss |= 8;
    else
        g_wifi_chan = v;
    if (!parse_u16(g_cfg[F_BT_ID], g_cfg_len[F_BT_ID], &g_bt_comp))
        miss |= 16;
    g_wifi_ok = !miss;
    return miss;
}

static uint32_t m_param(uint32_t at, uint32_t id, const uint8_t *p, uint32_t n, uint32_t text) {
    uint32_t len = 4u + n + (text ? 1u : 0u);
    g_msg[at] = (uint8_t)(len >> 8), g_msg[at + 1] = (uint8_t)len;
    g_msg[at + 2] = (uint8_t)(id >> 8), g_msg[at + 3] = (uint8_t)id;
    cpy(g_msg + at + 4, p, n);
    if (text)
        g_msg[at + 4 + n] = 0;
    return at + len;
}

static uint32_t m_head(uint32_t id) {
    g_msg[0] = 0x40, g_msg[1] = 0x40, g_msg[4] = (uint8_t)(id >> 8), g_msg[5] = (uint8_t)id;
    return 6;
}

static uint32_t m_done(uint32_t len) {
    g_msg[2] = (uint8_t)(len >> 8), g_msg[3] = (uint8_t)len;
    return len;
}

static void wifi_request(void *hl, const char *from) {
    const char *why;
    if (!g_wifi_ok)
        why = "incomplete Wi-Fi configuration";
    else if (g_q & Q_5703)
        why = "already pending";
    else if (g_n5703 >= WIFI_MAX)
        why = "per-session limit reached";
    else {
        g_q |= Q_5703;
        why = "pending";
    }
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: %s, AccessoryWiFiConfigurationInformation (0x5703) %s\n", from, why);
}

__attribute__((noinline)) static void queue_tick(void *hl) {
    uint8_t v[2];
    uint32_t at, id;
    if (!g_q || !g_connected || g_stop || g_tx_error || g_stage != STAGE_LINK || g_data_state != DATA_NONE ||
        g_job != JOB_NONE)
        return;
    v[0] = (uint8_t)(g_bt_comp >> 8), v[1] = (uint8_t)g_bt_comp;
    if (g_q & Q_4E01) {
        g_q &= ~(uint32_t)Q_4E01;
        g_n4e01++;
        id = 0x4e01;
        at = m_head(id);
        g_msg[at] = 0x00, g_msg[at + 1] = 0x0f, g_msg[at + 2] = 0x00, g_msg[at + 3] = 0x00;
        at = m_param(at + 4, 0, v, 2, 0);
        at = m_param(at, 1, (const uint8_t *)"\x01", 1, 0);
    } else if (g_q & Q_4E03) {
        g_q &= ~(uint32_t)Q_4E03;
        g_n4e03++;
        id = 0x4e03;
        at = m_param(m_head(id), 0, v, 2, 0);
    } else {
        uint8_t b[2] = {(uint8_t)g_wifi_sec, (uint8_t)g_wifi_chan};
        g_q &= ~(uint32_t)Q_5703;
        g_n5703++;
        id = 0x5703;
        at = m_param(m_head(id), 1, (const uint8_t *)g_cfg[F_WIFI_SSID], g_cfg_len[F_WIFI_SSID], 1);
        at = m_param(at, 2, (const uint8_t *)g_cfg[F_WIFI_PASS], g_cfg_len[F_WIFI_PASS], 1);
        at = m_param(at, 3, b, 1, 0);
        at = m_param(at, 4, b + 1, 1, 0);
    }
    m_done(at);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: send 0x%04x (%u bytes)\n", id, at);
    make_data(g_msg, at);
    retry_tick(hl);
}

static void log_params(void *hl, const char *name, const uint8_t *p, uint32_t n) {
    uint8_t ids[16], lens[16];
    char ti[33], tl[33];
    uint32_t i, k;
    for (i = 6, k = 0; i + 4 <= n && k < 8;) {
        uint32_t len = ((uint32_t)p[i] << 8) | p[i + 1];
        ids[2 * k] = p[i + 2], ids[2 * k + 1] = p[i + 3];
        lens[2 * k] = p[i], lens[2 * k + 1] = p[i + 1];
        k++;
        if (len < 4)
            break;
        i += len;
    }
    hex(ti, ids, 2 * k);
    hex(tl, lens, 2 * k);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: %s, parameter IDs %s, lengths %s\n", name, ti, tl);
}
#endif

static void on_control(void *hl, const uint8_t *p, uint32_t n) {
    uint32_t id, i, k;
    char ids[2 * 16 + 1];
    uint8_t rej[16];
    if (n < 6 || p[0] != 0x40 || p[1] != 0x40 || (((uint32_t)p[2] << 8) | p[3]) != n) {
        g_rx_bad++;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: invalid control message (%u bytes)\n", n);
        return;
    }
    id = ((uint32_t)p[4] << 8) | p[5];
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: message 0x%04x (%u bytes)\n", id, n);
    if (id == 0x1d00) {
        g_start_ident++;
        if (!g_ident_len)
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: no identification from iap2.cfg; acknowledgement only\n");
        else if (g_data_state != DATA_NONE)
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: own packet pending; acknowledgement only\n");
        else if (g_ident_sent >= ID_MAX)
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: identification limit %u reached; acknowledgement only\n", ID_MAX);
        else {
            g_ident_sent++;
            make_data(g_ident, g_ident_len);
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: send IdentificationInformation #%u (%u bytes)\n",
                g_ident_sent, g_ident_len);
        }
    } else if (id == 0x1d02) {
        g_result = RES_ACCEPTED;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: IdentificationAccepted (0x1D02)\n");
    } else if (id == 0x1d03) {

        g_result = RES_REJECTED;
        for (i = 6, k = 0; i + 4 <= n && k < 8;) {
            uint32_t len = ((uint32_t)p[i] << 8) | p[i + 1];
            rej[2 * k] = p[i + 2], rej[2 * k + 1] = p[i + 3];
            k++;
            if (len < 4)
                break;
            i += len;
        }
        hex(ids, rej, 2 * k);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: IdentificationRejected (0x1D03), parameter IDs %s\n", ids);
    } else if (id == 0xaa00) {
        const char *why;
        g_auth_req++;
        if (g_instance != 0)
            why = "not on foreign SPP instance";
        else if (g_cert_sess)
            why = "already pending in this session";
        else if (g_job != JOB_NONE)
            why = "chip busy";
        else if (g_jobs >= CHIP_JOBS)
            why = "per-start limit reached";
        else {
            g_job = JOB_CERT, g_cert_sess = 1;
            g_job_ms = now_ms(), g_job_cfm = 0;
            why = "pending";
        }
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: RequestAuthenticationCertificate (0xAA00), certificate %s\n", why);
    } else if (id == 0xaa02) {
        const char *why;
        uint32_t bad = check_challenge(p, n);
        g_chal_req++;
        if (g_instance != 0)
            why = "not on foreign SPP instance";
        else if (!g_cert_sent)
            why = "certificate not sent";
        else if (bad)
            why = "invalid challenge";
        else if (g_sign_sess >= SIGN_MAX)
            why = "per-session limit reached";
        else if (g_job != JOB_NONE)
            why = "chip busy";
        else if (g_jobs >= CHIP_JOBS)
            why = "per-start limit reached";
        else {
            g_chal[0] = 0, g_chal[1] = (uint8_t)CHAL_LEN;
            cpy(g_chal + 2, p + 10, CHAL_LEN);
            g_job = JOB_SIGN, g_sign_sess++;
            g_job_ms = now_ms(), g_job_cfm = 0;
            why = "pending";
        }
        Log(hl, WAA_LOG_LEVEL,
            "WCP_BT: RequestAuthenticationChallengeResponse (0xAA02, challenge %u bytes), signature %s\n",
            bad ? bad - 1u : CHAL_LEN, why);
    } else if (id == 0xaa04) {
        g_auth_res = RES_REJECTED;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: AuthenticationFailed (0xAA04)\n");
    } else if (id == 0xaa05) {
        g_auth_res = RES_ACCEPTED;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: AuthenticationSucceeded (0xAA05)\n");
#if WCP_V7C
        if (!g_after_auth && g_wifi_ok) {
            g_after_auth = 1;
            g_q |= Q_4E01 | Q_4E03;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: 4E01 and 4E03 pending\n");
        }
    } else if (id == 0x5702) {
        g_n5702++;
        wifi_request(hl, "RequestAccessoryWiFiConfigurationInformation (0x5702)");
    } else if (id == 0x4e0e) {
        g_n4e0e++;
        log_params(hl, "DeviceTransportIdentifierNotification (0x4E0E)", p, n);
        wifi_request(hl, "after 0x4E0E");
    } else if (id == 0x4e0d) {
        g_n4e0d++;
        g_4e0d = n >= 11 && p[6] == 0 && p[7] == 5 && p[8] == 0 && p[9] == 0 ? p[10] : 0xffu;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: DeviceWirelessCarPlayStatus (0x4E0D) value %u\n", g_4e0d);
    } else if (id == 0x4300 || id == 0x4301) {
        log_params(hl, "CarPlay message 0x43xx", p, n);
#endif
    }
}

static void on_packet(void *hl, const uint8_t *b, uint32_t len) {
    uint32_t ctrl = b[4], psn = b[5], pan = b[6], sess = b[7];
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: RX packet ctrl=0x%02x psn=0x%02x pan=0x%02x session=%u len=%u\n", ctrl,
        psn, pan, sess, len);
    if (g_stage == STAGE_DETECT)
        return;
    if (ctrl & CTRL_RST) {
        g_stop = 1;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: phone RST; stopping transmission\n");
        return;
    }
    if (g_stage == STAGE_SYN) {
        if ((ctrl & (CTRL_SYN | CTRL_ACK)) == (CTRL_SYN | CTRL_ACK) && pan == SYN_PSN) {
            g_peer_psn = psn;
            g_my_psn = SYN_PSN;
            g_stage = STAGE_LINK;
            g_syn_now = 0;
            g_ack_pending = 1;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: SYN+ACK psn=0x%02x; send ACK\n", psn);
        }
        return;
    }
    if (ctrl & CTRL_SYN) {
        if ((ctrl & CTRL_ACK) && psn == g_peer_psn) {
            g_rx_dup++;
            g_ack_pending = 1;
        }
        return;
    }
    if ((ctrl & CTRL_ACK) && g_data_state == DATA_WAIT && pan == g_data[5]) {
        g_data_state = DATA_NONE;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: packet psn=0x%02x acknowledged after %u sends\n", pan, g_data_tries);
    }
    if (len == 9)
        return;
    if (psn == g_peer_psn) {
        g_rx_dup++;
        g_ack_pending = 1;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: duplicate psn=0x%02x; acknowledge again\n", psn);
        return;
    }
    if (psn != ((g_peer_psn + 1u) & 0xffu)) {
        g_rx_order++;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: unexpected psn=0x%02x (last 0x%02x); discarded\n", psn, g_peer_psn);
        return;
    }
    g_peer_psn = psn;
    g_ack_pending = 1;
    if (sess != 1) {
        g_rx_other++;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: session %u; acknowledgement only\n", sess);
        return;
    }
    on_control(hl, b + 9, len - 10u);
}

static int is_detect(const uint8_t *d) {
    uint32_t i;
    for (i = 0; i < sizeof(IAP2_DETECT); i++)
        if (d[i] != IAP2_DETECT[i])
            return 0;
    return 1;
}

static void rx_parse(void *hl) {
    uint32_t pos = 0, avail, len;
    const uint8_t *b;
    while (pos < g_rx_len) {
        b = g_rx + pos;
        avail = g_rx_len - pos;
        if (b[0] != 0xff) {
            pos++;
            continue;
        }
        if (avail < 2)
            break;
        if (b[1] == 0x55) {
            if (avail < sizeof(IAP2_DETECT))
                break;
            if (is_detect(b)) {
                pos += sizeof(IAP2_DETECT);
                Log(hl, WAA_LOG_LEVEL, "WCP_BT: RX iAP2 detection\n");
                if (g_stage == STAGE_DETECT) {
                    g_stage = STAGE_SYN;
                    g_syn_now = 1;
                    Log(hl, WAA_LOG_LEVEL, "WCP_BT: detection answered; send link SYN\n");
                }
            } else {
                pos++;
            }
            continue;
        }
        if (b[1] != 0x5a) {
            pos++;
            continue;
        }
        if (avail < 9)
            break;
        len = ((uint32_t)b[2] << 8) | b[3];
        if (sum8(b, 9) || len < 9 || len > RX_MAX) {
            g_rx_bad++;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: RX header discarded (checksum or length %u)\n", len);
            pos++;
            continue;
        }
        if (avail < len)
            break;
        if (len > 9 && sum8(b + 9, len - 9)) {
            g_rx_bad++;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: RX packet discarded (payload checksum, %u bytes)\n", len);
            pos += len;
            continue;
        }
        on_packet(hl, b, len);
        pos += len;
    }
    if (pos) {
        cpy(g_rx, g_rx + pos, g_rx_len - pos);
        g_rx_len -= pos;
    }
}

static void rx_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *data;
    uint32_t n;
    (void)opcode;
    if (count < 3 || !node || !(data = PA_PTR(node, 2)) || !(n = PA_SIZE(node, 2)))
        return;
    g_rx_parts++;
    g_rx_bytes += n;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: RX chunk #%u len=%u total=%u\n", g_rx_parts, n, g_rx_bytes);
    if (!g_connected)
        return;
    if (n > RX_MAX - g_rx_len) {
        g_rx_bad++;
        Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: receive buffer full; %u bytes discarded\n", g_rx_len);
        g_rx_len = 0;
        if (n > RX_MAX)
            return;
    }
    cpy(g_rx + g_rx_len, data, n);
    g_rx_len += n;
    rx_parse(HL_OF(ctx));
}

static void flow_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *p0 = pa_byte(node, count, 0), *p1 = pa_byte(node, count, 1);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: flow instance=%d value=%d\n", p0 ? p0[0] : -1,
        p1 ? p1[0] : -1);
    if (p0 && p1 && p0[0] == g_instance)
        g_flow = p1[0] != 0;
}

static void cfm6301_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *p0 = pa_byte(node, count, 0);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: 0x6301 value=%d\n", p0 ? p0[0] : -1);
}

static void tx_cfm_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *p0 = pa_byte(node, count, 0), *p1 = pa_byte(node, count, 1);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: TX confirmation instance=%d status=%d\n",
        p0 ? p0[0] : -1, p1 ? p1[0] : -1);
    if (g_job != JOB_NONE)
        g_job_cfm = 1;
    g_tx_wait = 0;
    if (p1 && p1[0] && g_connected) {
        g_tx_error = 1;
        Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: send error; stopping transmission\n");
    }
}

static void trace(void *hl, uint32_t opcode, const uint8_t *p, uint32_t n) {
    char text[2 * 4 + 1];
    if (!g_trace_left || (opcode & 0xf000u) != 0x6000u)
        return;
    g_trace_left--;
    g_trace_no++;
    hex(text, p, opcode == OPC_SPP_RX ? 0 : n < 4 ? n : 4);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: HIF #%u op=0x%04x len=%u data=%s\n", g_trace_no, opcode, n, text);
}

static void lifecycle(void *hl, uint32_t opcode, const uint8_t *p, uint32_t n) {
    uint32_t off, function, instance, status = p[0];
    if (opcode == OPC_CONNECTED && n == 12)
        off = 7;
    else if (opcode == OPC_DISCONNECTED && n == 13)
        off = 8;
    else
        return;
    function = ((uint32_t)p[off] << 24) | ((uint32_t)p[off + 1] << 16) |
               ((uint32_t)p[off + 2] << 8) | p[off + 3];
    instance = p[off + 4];
    if (function == FUNCTION_HFP) {
        uint32_t i;
        if (opcode == OPC_CONNECTED && status == 0) {
            for (i = 0; i < 6; i++)
                g_hfp_addr[i] = p[1 + i];
            g_hfp_up = 1;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: hands-free connected; SPP request eligible\n");
        } else if (opcode == OPC_DISCONNECTED) {
            g_hfp_up = 0;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: hands-free disconnected\n");
        }
        return;
    }
    if (function != FUNCTION_SPP)
        return;
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: SPP %s status=0x%02x instance=%u%s\n",
        opcode == OPC_CONNECTED ? "connected" : "disconnected", status, instance,
        g_out_pending ? " (own request)" : "");
    g_out_pending = 0;
    if (opcode == OPC_CONNECTED && (status == 0 || status == 0x80) && instance <= 1) {
        g_connected = 1;
        g_instance = instance;
        g_rx_parts = g_rx_bytes = 0;
        g_sends = g_cap_logged = 0;
        g_stage = STAGE_DETECT;
        g_syn_now = g_ack_pending = 0;
        g_my_psn = SYN_PSN;
        g_peer_psn = 0;
        g_flow = g_tx_error = g_stop = g_tx_wait = 0;
        g_rx_len = g_out_len = g_out_off = 0;
        g_data_state = DATA_NONE;
        g_data_tries = 0;
        g_ident_sent = g_result = g_auth_req = g_start_ident = 0;
        g_job = JOB_NONE;
        g_cert_sess = g_cert_sent = g_sign_sess = g_sig_sent = g_chal_req = g_auth_res = 0;
#if WCP_V7C
        g_q = g_after_auth = 0;
        g_n4e01 = g_n4e03 = g_n5702 = g_n5703 = g_n4e0e = g_n4e0d = 0;
        g_4e0d = 0xffu;
#endif
        g_rx_bad = g_rx_dup = g_rx_order = g_rx_other = 0;
        g_trace_left = TRACE_MAX;
        g_trace_no = 0;
        start_out(hl, IAP2_DETECT, sizeof(IAP2_DETECT), "iAP2 detection");
    } else if (opcode == OPC_DISCONNECTED && instance == g_instance) {
        g_connected = 0;
        g_syn_now = g_ack_pending = 0;
        g_out_len = g_out_off = 0;
        g_data_state = DATA_NONE;
        g_job = JOB_NONE;
        Log(hl, WAA_LOG_LEVEL,
            "WCP_BT: session ended, RX %u chunks/%u bytes, TX %u, stage %u, 1D00 %u, 1D01 %u, "
            "result %u, AA00 %u, AA01 %u, AA02 %u, AA03 %u, authentication %u, discarded %u/%u/%u/%u\n",
            g_rx_parts, g_rx_bytes, g_sends, g_stage, g_start_ident, g_ident_sent, g_result, g_auth_req,
            g_cert_sent, g_chal_req, g_sig_sent, g_auth_res, g_rx_bad, g_rx_dup, g_rx_order, g_rx_other);
#if WCP_V7C
        g_q = 0;
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: V7c-1: 4E01 %u, 4E03 %u, 5702 %u, 5703 %u, 4E0E %u, 4E0D %u (last %u)\n",
            g_n4e01, g_n4e03, g_n5702, g_n5703, g_n4e0e, g_n4e0d, g_4e0d);
#endif
    }
}
#endif

static void wcp_register(void *handler) {
    void *hl = HL_OF(handler);
    g_handler = handler;
#if WCP_MODE == 2
    RegisterCmd(hl, OPC_UUID_SET, 1, 6, "(1 instance, 1 status)");
    RegisterHandler(hl, OPC_UUID_SET, (void *)uuid_cb);
    RegisterCmd(hl, OPC_UUID_SET, 0, 6, "(1 instance, " SCHEMA_DATA ")");
    UpdateCmd(hl, OPC_UUID_SET, 0, "WCP_SPP_UUID_SET_REQ", "instance=%d, len=%d, data=0x%s", 1000);
    UpdateCmd(hl, OPC_UUID_SET, 1, "WCP_SPP_UUID_SET_CFM", "instance=%d, status=%d", 0);
#else
    uint32_t err, missing = 0;
    RegisterCmd(hl, OPC_SPP_TX, 3, 6, "(1 instance, " SCHEMA_DATA ")");
    UpdateCmd(hl, OPC_SPP_TX, 3, "WCP_SPP_TX", "instance=%d, len=%d", 0);
    RegisterCmd(hl, OPC_SPP_TX, 1, 6, "(1 instance, 1 status)");
    RegisterHandler(hl, OPC_SPP_TX, (void *)tx_cfm_cb);
    RegisterCmd(hl, OPC_SPP_RX, 2, 6, "(1 marker, " SCHEMA_DATA ")");
    RegisterHandler(hl, OPC_SPP_RX, (void *)rx_cb);
    RegisterCmd(hl, OPC_SPP_FLOW, 2, 6, "(1 instance, 1 value)");
    RegisterHandler(hl, OPC_SPP_FLOW, (void *)flow_cb);
    RegisterCmd(hl, OPC_SPP_6301, 1, 6, "(1 value)");
    RegisterHandler(hl, OPC_SPP_6301, (void *)cfm6301_cb);
    err = load_cfg();
    if (!err)
        missing = build_ident();
    Log(hl, WAA_LOG_LEVEL,
        "WCP_BT: iap2.cfg error %u, %u bytes, lines skipped %u, values too long %u, missing 0x%x, "
        "identification %u bytes\n",
        err, g_cfg_bytes, g_cfg_skipped, g_cfg_toolong, missing, g_ident_len);
#if WCP_V7C
    {
        uint32_t wm = err ? 0x1fu : wifi_prepare();
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: V7c-1, Wi-Fi fields missing 0x%x, security %u, channel %u\n", wm,
            g_wifi_sec, g_wifi_chan);
    }
#endif
#endif
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: registered, mode %d\n", WCP_MODE);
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
#endif
void wcp_register_entry(void *handler) { wcp_register(handler); }

typedef uint16_t *(*parse_fn)(uint16_t *, void *, const uint8_t *, uint32_t, uint32_t);
uint16_t *wcp_rx(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag) {
    uint32_t offset = 0, opcode = 0, payload = 0;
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
    if (!top || !opcode)
        return result;
#if WCP_MODE == 2
    if (opcode == OPC_APP_INIT && !g_uuid_sent) {
        g_uuid_sent = 1;
        send_uuid_set(hl, UUID_16, SPP_1101, sizeof(SPP_1101));
    }
#else
    if (opcode == OPC_CONNECTED || opcode == OPC_DISCONNECTED)
        lifecycle(hl, opcode, buf + offset + 4u, payload);
    if (g_connected) {
        trace(hl, opcode, buf + offset + 4u, payload);
        retry_tick(hl);
    }

    if (g_job != JOB_NONE &&
        ((g_job_cfm && g_out_off >= g_out_len && !g_ack_pending) || now_ms() - g_job_ms >= CHIP_DELAY_MS))
        chip_job(hl);
#if WCP_V7C
    if (g_q)
        queue_tick(hl);
#endif
#endif
    return result;
}

#if WCP_MODE == 1

typedef void (*disconnect_fn)(void *, uint32_t, uint32_t);
void wcp_disconnect(void *dm, uint32_t function, uint32_t instance) {
    if (g_connected && (function & FUNCTION_SPP) && function != FUNCTION_SPP) {
        if (g_handler)
            Log(HL_OF(g_handler), WAA_LOG_LEVEL,
                "WCP_BT: disconnect function=0x%x -> 0x%x (SPP retained)\n", function,
                function & ~FUNCTION_SPP);
        function &= ~FUNCTION_SPP;
    } else if (g_connected && (function & FUNCTION_SPP) && g_handler) {
        Log(HL_OF(g_handler), WAA_LOG_LEVEL, "WCP_BT: SPP-only disconnect passed through\n");
    }
    ((disconnect_fn)WA_DISCONNECT_DEVICE)(dm, function, instance);
}

typedef void (*connect_fn)(void *, uint32_t, uint64_t, uint32_t, uint32_t);
static int same_as_hfp(uint64_t a) {
    uint64_t be = 0, le = 0;
    uint32_t i;
    for (i = 0; i < 6; i++) {
        be = (be << 8) | g_hfp_addr[i];
        le = (le << 8) | g_hfp_addr[5 - i];
    }
    a &= 0xffffffffffffull;
    return a == be || a == le;
}
void wcp_connect(void *dm, uint32_t r1, uint64_t bdaddr, uint32_t function, uint32_t instance) {
    uint32_t now;
    if (g_handler && function == FUNCTION_MSG && g_hfp_up && !g_connected && g_out_count < OUT_MAX &&
        same_as_hfp(bdaddr)) {
        now = now_ms();
        if (!g_out_count || now - g_out_ms >= OUT_GAP_MS) {
            g_out_count++;
            g_out_ms = now;
            g_out_pending = 1;
            Log(HL_OF(g_handler), WAA_LOG_LEVEL,
                "WCP_BT: SPP substituted for message request #%u t=%u\n", g_out_count, now);
            ((connect_fn)WA_CONNECT_DEVICE)(dm, FUNCTION_SPP, bdaddr, FUNCTION_SPP, 0);
            return;
        }
    }
    ((connect_fn)WA_CONNECT_DEVICE)(dm, r1, bdaddr, function, instance);
}
#endif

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
