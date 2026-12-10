/* Phase B2 Bluetooth probe for P0254 wirelessadapter.main.
 *
 * Reconstructed from the retained later prototype and the B2 research record.
 * WCP_V2 adds the C2 v2 disconnect detour and 0x6301 confirmation handler.
 * WCP_V3 adds the C2 v3 bounded detection/SYN retry and HIF trace.
 * WCP_V4 adds a bounded outgoing SPP request after a stock connection request.
 * WCP_V5 substitutes SPP for one message-profile request instead.
 * WCP_V6 completes detection, SYN, SYN+ACK, and ACK, then logs later traffic.
 * The HIF interface and parts of the registration pattern derive from
 * MIB STD2 WirelessBridge (Copyright (c) 2026 MIB STD2 WirelessBridge
 * contributors, MIT); see ../../third_party/mib-std2-wirelessbridge-LICENSE.
 * Original P0254 mappings and B2 changes are covered by the repository license.
 *
 * This source contains no vehicle address or Wi-Fi credentials. RX hex logs
 * can contain private payload bytes and must stay in private storage.
 */
#define WAA_ROLE_WA
#include <stddef.h>
#include <stdint.h>
#include "hif.h"

#if WCP_MODE != 1 && WCP_MODE != 2
#error "Set WCP_MODE to 1 (probe) or 2 (restore)"
#endif
#ifndef WCP_V2
#define WCP_V2 0
#endif
#ifndef WCP_V3
#define WCP_V3 0
#endif
#ifndef WCP_V4
#define WCP_V4 0
#endif
#ifndef WCP_V5
#define WCP_V5 0
#endif
#ifndef WCP_V6
#define WCP_V6 0
#endif
#if WCP_V2 && WCP_MODE != 1
#error "WCP_V2 requires WCP_MODE=1"
#endif
#if WCP_V3 && !WCP_V2
#error "WCP_V3 requires WCP_V2=1"
#endif
#if WCP_V4 && !WCP_V3
#error "WCP_V4 requires WCP_V3=1"
#endif
#if WCP_V5 && !WCP_V4
#error "WCP_V5 requires WCP_V4=1"
#endif
#if WCP_V6 && !WCP_V5
#error "WCP_V6 requires WCP_V5=1"
#endif

#define OPC_APP_INIT 0x0401u
#define OPC_CONNECTED 0x0407u
#define OPC_DISCONNECTED 0x0409u
#define OPC_UUID_SET 0x6205u
#define OPC_SPP_TX 0x6200u
#define OPC_SPP_RX 0x6300u
#define OPC_SPP_FLOW 0x6302u
#define OPC_SPP_CONFIRM 0x6301u
#define FUNCTION_SPP 1u
#define FUNCTION_HFP 2u
#define FUNCTION_MSG 0x400u
#define LOG_HEX_MAX 48u
#define SCHEMA_DATA "17, 13 data"
#if WCP_V3
#define RETRY_MS 700u
#define MAX_SENDS 20u
#define TRACE_MAX 300u
#endif
#if WCP_V6
#define SYN_RETRY_MS 2000u
#define SYN_PSN 0x24u
enum { STAGE_DETECT, STAGE_SYN, STAGE_LINK };
enum { PEND_NONE, PEND_SYN, PEND_ACK };
#endif
#if WCP_V4
#define OUT_MAX 3u
#define OUT_GAP_MS 20000u
#endif

enum { UUID_16 = 1, UUID_128 = 3 };

#if !WCP_V4
static const uint8_t SPP_UUID[2] = {0x11, 0x01};
#endif
#if WCP_MODE == 1
#if !WCP_V4
static const uint8_t IAP2_UUID[16] = {0x00, 0x00, 0x00, 0x00, 0xde, 0xca, 0xfa, 0xde,
                                    0xde, 0xca, 0xde, 0xaf, 0xde, 0xca, 0xca, 0xff};
#endif
static const uint8_t IAP2_DETECT[6] = {0xff, 0x55, 0x02, 0x00, 0xee, 0x10};
#if WCP_V3
/* Fixed 29-byte link SYN observed from the head unit's USB iAP2 driver. */
static const uint8_t IAP2_SYN[29] = {0xff, 0x5a, 0x00, 0x1d, 0x80, 0x24, 0x00, 0x00, 0xe6,
                                    0x01, 0x01, 0x10, 0x00, 0x07, 0xd0, 0x00, 0x16, 0x1e,
                                    0x01, 0x01, 0x00, 0x02, 0x02, 0x01, 0x01, 0x03, 0x02,
                                    0x01, 0xd5};
#endif
#endif

static void *g_handler;
#if !WCP_V4
static uint32_t g_uuid_sent;
#endif
static uint32_t g_in_rx;
#if WCP_MODE == 1
static uint32_t g_connected;
static uint32_t g_instance;
static uint32_t g_rx_packets;
static uint32_t g_rx_bytes;
#if WCP_V3
static uint32_t g_sends;
static uint32_t g_last_ms;
static uint32_t g_trace_left;
static uint32_t g_trace_no;
#endif
#if WCP_V4
static uint8_t g_hfp_addr[6];
static uint32_t g_hfp_up;
static uint32_t g_out_count;
static uint32_t g_out_ms;
static uint32_t g_out_pending;
#endif
#if WCP_V6
static uint32_t g_stage;
static uint32_t g_pending;
static uint8_t g_ack[9];
#endif
#endif

static uint32_t opcode_of(void *hl, const uint8_t *buf, uint32_t len, uint32_t *offset) {
    uint32_t prefix = (*(const volatile uint8_t *)((const char *)hl + WA_ASIP_PREFIX)) ? 3u : 0u;
    if (!buf || len < prefix + 4u)
        return 0;
    *offset = prefix;
    return (uint32_t)buf[prefix] | ((uint32_t)buf[prefix + 1] << 8);
}

#if WCP_MODE == 1
static void hex(char *out, const uint8_t *bytes, uint32_t length) {
    static const char digits[] = "0123456789abcdef";
    for (uint32_t i = 0; i < length; i++) {
        out[2 * i] = digits[bytes[i] >> 4];
        out[2 * i + 1] = digits[bytes[i] & 15];
    }
    out[2 * length] = 0;
}
#endif

/* The module's UUID request contains instance, u16 length and raw UUID block. */
#if !WCP_V4
static void send_uuid_set(void *hl, uint32_t service_type, const uint8_t *uuid, uint32_t length) {
    uint8_t block[20];
    uint8_t instance = 0;
    uint32_t used = 0;
    block[used++] = UUID_16;
    block[used++] = SPP_UUID[0];
    block[used++] = SPP_UUID[1];
    block[used++] = (uint8_t)service_type;
    for (uint32_t i = 0; i < length; i++)
        block[used++] = uuid[i];
    uint16_t blob_length = (uint16_t)used;
    struct hif_param params[3] = {
        {&instance, 1, 0}, {&blob_length, 2, 0}, {block, (uint16_t)used, 0}
    };
    BuildAndQueueMessage(hl, OPC_UUID_SET, 3u, params, 0);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: UUID set request type=%u bytes=%u\n", service_type, used);
}

static void uuid_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *instance = pa_byte(node, count, 0);
    const uint8_t *status = pa_byte(node, count, 1);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: UUID set response instance=%d status=%d\n",
        instance ? instance[0] : -1, status ? status[0] : -1);
}
#endif

#if WCP_MODE == 1
#if WCP_V3
/* QNX timeb has room for platform padding; the spare area bounds the write. */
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
#endif
static void spp_send(void *hl, const uint8_t *data, uint16_t length) {
    uint8_t instance = (uint8_t)g_instance;
    uint16_t encoded_length = length;
    struct hif_param params[3] = {
        {&instance, 1, 0}, {&encoded_length, 2, 0}, {data, length, 0}
    };
    BuildAndQueueMessage(hl, OPC_SPP_TX, 3u, params, 0);
#if !WCP_V3
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: iAP2 detection sent, bytes=%u\n", length);
#endif
}

#if WCP_V3
#if WCP_V6
static int is_detect(const uint8_t *data, uint32_t length) {
    if (length < sizeof(IAP2_DETECT))
        return 0;
    for (uint32_t i = 0; i < sizeof(IAP2_DETECT); i++)
        if (data[i] != IAP2_DETECT[i])
            return 0;
    return 1;
}

static int is_synack(const uint8_t *data, uint32_t length) {
    if (length < 9 || data[0] != 0xff || data[1] != 0x5a ||
        (data[4] & 0xc0u) != 0xc0u || data[6] != SYN_PSN)
        return 0;
    uint32_t declared = ((uint32_t)data[2] << 8) | data[3];
    if (declared != length)
        return 0;
    uint32_t sum = 0;
    for (uint32_t i = 0; i < 9; i++)
        sum += data[i];
    return (sum & 0xffu) == 0;
}

static void send_packet(void *hl, const uint8_t *data, uint16_t length, const char *label) {
    if (g_sends >= MAX_SENDS)
        return;
    g_sends++;
    g_last_ms = now_ms();
    spp_send(hl, data, length);
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: TX #%u %s (%u bytes) t=%u\n",
        g_sends, label, length, g_last_ms);
}

/* A receive callback only records the next packet. The outer ParseMessage
 * detour sends it once stock parsing and its callback have returned. */
static void retry_tick(void *hl) {
    if (!g_connected)
        return;
    uint32_t pending = g_pending;
    g_pending = PEND_NONE;
    if (pending == PEND_SYN)
        send_packet(hl, IAP2_SYN, sizeof(IAP2_SYN), "link SYN");
    else if (pending == PEND_ACK)
        send_packet(hl, g_ack, sizeof(g_ack), "link ACK");
    else if (g_stage == STAGE_DETECT && now_ms() - g_last_ms >= RETRY_MS)
        send_packet(hl, IAP2_DETECT, sizeof(IAP2_DETECT), "iAP2 detection");
    else if (g_stage == STAGE_SYN && now_ms() - g_last_ms >= SYN_RETRY_MS)
        send_packet(hl, IAP2_SYN, sizeof(IAP2_SYN), "link SYN");
}
#else
/* Even packet numbers send detection, odd ones send the fixed link SYN. */
static void send_next(void *hl) {
    uint32_t n = g_sends++;
    g_last_ms = now_ms();
    if (n & 1u)
        spp_send(hl, IAP2_SYN, sizeof(IAP2_SYN));
    else
        spp_send(hl, IAP2_DETECT, sizeof(IAP2_DETECT));
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: TX #%u %s (%u bytes) t=%u\n", n + 1,
        (n & 1u) ? "link SYN" : "iAP2 detection", (n & 1u) ? 29u : 6u, g_last_ms);
}

/* Retries are checked only after an incoming HIF message. */
static void retry_tick(void *hl) {
    if (!g_connected || g_rx_packets || g_sends >= MAX_SENDS)
        return;
    if (now_ms() - g_last_ms >= RETRY_MS)
        send_next(hl);
}
#endif

static void trace_hif(void *hl, uint32_t opcode, const uint8_t *data, uint32_t length) {
    char text[2 * LOG_HEX_MAX + 1];
#if WCP_V6
    if ((opcode & 0xf000u) != 0x6000u)
        return;
#endif
    if (!g_trace_left)
        return;
    g_trace_left--;
    g_trace_no++;
    if ((opcode & 0xf000u) == 0x6000u) {
        hex(text, data, length < LOG_HEX_MAX ? length : LOG_HEX_MAX);
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: HIF #%u op=0x%04x len=%u data=%s%s\n",
            g_trace_no, opcode, length, text, length > LOG_HEX_MAX ? "..." : "");
    } else {
        Log(hl, WAA_LOG_LEVEL, "WCP_BT: HIF #%u op=0x%04x len=%u\n",
            g_trace_no, opcode, length);
    }
}
#endif

static void rx_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    char text[2 * LOG_HEX_MAX + 1];
    const uint8_t *data;
    uint32_t length;
    (void)opcode;
    if (count < 3 || !node || !(data = PA_PTR(node, 2)) || !(length = PA_SIZE(node, 2)))
        return;
    g_rx_packets++;
    g_rx_bytes += length;
    hex(text, data, length < LOG_HEX_MAX ? length : LOG_HEX_MAX);
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: RX packets=%u length=%u total=%u data=%s%s\n",
        g_rx_packets, length, g_rx_bytes, text, length > LOG_HEX_MAX ? "..." : "");
#if WCP_V6
    if (!g_connected || g_pending)
        return;
    if (g_stage == STAGE_DETECT && is_detect(data, length)) {
        g_stage = STAGE_SYN;
        g_pending = PEND_SYN;
        Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: detection answered; queue link SYN\n");
    } else if (g_stage == STAGE_SYN && is_synack(data, length)) {
        uint32_t sum = 0;
        g_ack[0] = 0xff; g_ack[1] = 0x5a; g_ack[2] = 0;
        g_ack[3] = 9; g_ack[4] = 0x40; g_ack[5] = SYN_PSN;
        g_ack[6] = data[5]; g_ack[7] = 0;
        for (uint32_t i = 0; i < 8; i++)
            sum += g_ack[i];
        g_ack[8] = (uint8_t)(0u - sum);
        g_stage = STAGE_LINK;
        g_pending = PEND_ACK;
        Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: SYN+ACK psn=0x%02x; queue link ACK\n", data[5]);
    }
#endif
}

static void flow_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *instance = pa_byte(node, count, 0);
    const uint8_t *value = pa_byte(node, count, 1);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: flow instance=%d value=%d\n",
        instance ? instance[0] : -1, value ? value[0] : -1);
}

static void tx_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *instance = pa_byte(node, count, 0);
    const uint8_t *status = pa_byte(node, count, 1);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: TX confirm instance=%d status=%d\n",
        instance ? instance[0] : -1, status ? status[0] : -1);
}

#if WCP_V2
static void spp_confirm_cb(void *ctx, uint32_t opcode, uint32_t count, const void *node) {
    const uint8_t *value = pa_byte(node, count, 0);
    (void)opcode;
    Log(HL_OF(ctx), WAA_LOG_LEVEL, "WCP_BT: 0x6301 confirm value=%d\n",
        value ? value[0] : -1);
}
#endif

/* 0x0407 contains status, a six-byte address, big-endian function and instance.
 * V4 retains the address in RAM only to match the hands-free peer. */
static void lifecycle(void *hl, uint32_t opcode, const uint8_t *data, uint32_t length) {
    if (opcode == OPC_CONNECTED && length == 12) {
        uint32_t function = ((uint32_t)data[7] << 24) | ((uint32_t)data[8] << 16) |
                            ((uint32_t)data[9] << 8) | data[10];
        uint32_t instance = data[11];
#if WCP_V4
        if (function == FUNCTION_HFP) {
            if (data[0] == 0) {
                for (uint32_t i = 0; i < 6; i++)
                    g_hfp_addr[i] = data[1 + i];
                g_hfp_up = 1;
                Log(hl, WAA_LOG_LEVEL, "WCP_BT: hands-free connected; outgoing SPP eligible\n");
            }
            return;
        }
        if (function == FUNCTION_SPP) {
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: SPP connected status=0x%x instance=%u%s\n",
                data[0], instance, g_out_pending ? " after outgoing request" : "");
            g_out_pending = 0;
        }
#endif
        if (function == FUNCTION_SPP && (data[0] == 0 || data[0] == 0x80) &&
            instance <= 1 && !g_connected) {
            g_connected = 1;
            g_instance = instance;
            g_rx_packets = g_rx_bytes = 0;
#if WCP_V3
            g_sends = 0;
#if WCP_V6
            g_stage = STAGE_DETECT;
            g_pending = PEND_NONE;
#endif
            g_trace_left = TRACE_MAX;
            g_trace_no = 0;
#if WCP_V6
            send_packet(hl, IAP2_DETECT, sizeof(IAP2_DETECT), "iAP2 detection");
#else
            send_next(hl);
#endif
#else
            spp_send(hl, IAP2_DETECT, sizeof(IAP2_DETECT));
#endif
        }
    } else if (opcode == OPC_DISCONNECTED && length == 13) {
        uint32_t function = ((uint32_t)data[8] << 24) | ((uint32_t)data[9] << 16) |
                            ((uint32_t)data[10] << 8) | data[11];
#if WCP_V4
        if (function == FUNCTION_HFP) {
            g_hfp_up = 0;
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: hands-free disconnected\n");
            return;
        }
        if (function == FUNCTION_SPP) {
            Log(hl, WAA_LOG_LEVEL, "WCP_BT: SPP disconnected instance=%u%s\n",
                data[12], g_out_pending ? " after outgoing request" : "");
            g_out_pending = 0;
        }
#endif
        if (function == FUNCTION_SPP && data[12] == g_instance) {
            g_connected = 0;
#if WCP_V6
            g_pending = PEND_NONE;
            Log(hl, WAA_LOG_LEVEL,
                "WCP_BT: session ended; RX %u packets/%u bytes, TX %u, stage %u\n",
                g_rx_packets, g_rx_bytes, g_sends, g_stage);
#endif
        }
    }
}
#endif

static void wcp_register(void *handler) {
    void *hl = HL_OF(handler);
    g_handler = handler;
#if !WCP_V4
    g_uuid_sent = 0;
    RegisterCmd(hl, OPC_UUID_SET, 1, 6, "(1 instance, 1 status)");
    RegisterHandler(hl, OPC_UUID_SET, (void *)uuid_cb);
    RegisterCmd(hl, OPC_UUID_SET, 0, 6, "(1 instance, " SCHEMA_DATA ")");
    UpdateCmd(hl, OPC_UUID_SET, 0, "WCP_SPP_UUID_SET_REQ", "instance=%d, len=%d, data=0x%s", 1000);
    UpdateCmd(hl, OPC_UUID_SET, 1, "WCP_SPP_UUID_SET_CFM", "instance=%d, status=%d", 0);
#endif
#if WCP_MODE == 1
    g_connected = 0;
    RegisterCmd(hl, OPC_SPP_TX, 3, 6, "(1 instance, " SCHEMA_DATA ")");
    UpdateCmd(hl, OPC_SPP_TX, 3, "WCP_SPP_TX", "instance=%d, len=%d", 0);
    RegisterCmd(hl, OPC_SPP_TX, 1, 6, "(1 instance, 1 status)");
    RegisterHandler(hl, OPC_SPP_TX, (void *)tx_cb);
    RegisterCmd(hl, OPC_SPP_RX, 2, 6, "(1 marker, " SCHEMA_DATA ")");
    RegisterHandler(hl, OPC_SPP_RX, (void *)rx_cb);
    RegisterCmd(hl, OPC_SPP_FLOW, 2, 6, "(1 instance, 1 value)");
    RegisterHandler(hl, OPC_SPP_FLOW, (void *)flow_cb);
#if WCP_V2
    RegisterCmd(hl, OPC_SPP_CONFIRM, 1, 6, "(1 value)");
    RegisterHandler(hl, OPC_SPP_CONFIRM, (void *)spp_confirm_cb);
#endif
#endif
    Log(hl, WAA_LOG_LEVEL, "WCP_BT: registered mode=%d\n", WCP_MODE);
}

void wcp_register_entry(void *handler) { wcp_register(handler); }

/* Constructor detour: preserve arguments, call stock registration, then ours. */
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
#if !WCP_V4
    if (opcode == OPC_APP_INIT && !g_uuid_sent) {
        g_uuid_sent = 1;
#if WCP_MODE == 1
        send_uuid_set(hl, UUID_128, IAP2_UUID, sizeof(IAP2_UUID));
#else
        send_uuid_set(hl, UUID_16, SPP_UUID, sizeof(SPP_UUID));
#endif
    }
#endif
#if WCP_MODE == 1
#if WCP_V4
    if (opcode == OPC_CONNECTED || opcode == OPC_DISCONNECTED)
#else
    else if (opcode == OPC_CONNECTED || opcode == OPC_DISCONNECTED)
#endif
        lifecycle(hl, opcode, buf + offset + 4u, payload);
#if WCP_V3
    if (g_connected) {
        trace_hif(hl, opcode, buf + offset + 4u, payload);
        retry_tick(hl);
    }
#endif
#endif
    return result;
}

#if WCP_V2
/* The vehicle's mixed CarPlay disconnect request included SPP, HFP and PIM.
 * Keep SPP only while the probe has a connection. A pure SPP disconnect still
 * reaches the stock function unchanged. This is the third C2 v2 hook. */
typedef void (*disconnect_fn)(void *, uint32_t, uint32_t);
void wcp_disconnect(void *device_manager, uint32_t function, uint32_t instance) {
    if (g_connected && (function & FUNCTION_SPP) && function != FUNCTION_SPP) {
        if (g_handler)
            Log(HL_OF(g_handler), WAA_LOG_LEVEL,
                "WCP_BT: disconnect mask=0x%x -> 0x%x (SPP remains)\n",
                function, function & ~FUNCTION_SPP);
        function &= ~FUNCTION_SPP;
    }
#ifdef WCP_HOSTTEST
    test_disconnect(device_manager, function, instance);
#else
    ((disconnect_fn)WA_DISCONNECT_DEVICE)(device_manager, function, instance);
#endif
}
#endif

#if WCP_V4
/* V4 adds an SPP request after the stock call. V5 instead substitutes SPP for
 * one otherwise failing message-profile request, avoiding concurrent module
 * connection requests. Both require the same paired hands-free peer, no active
 * SPP link, at most three requests per boot, and at least 20 seconds apart.
 * Addresses are retained only in RAM for comparison and never logged. */
typedef void (*connect_fn)(void *, uint32_t, uint64_t, uint32_t, uint32_t);
static int same_as_hfp(uint64_t address) {
    uint64_t big = 0, little = 0;
    for (uint32_t i = 0; i < 6; i++) {
        big = (big << 8) | g_hfp_addr[i];
        little = (little << 8) | g_hfp_addr[5 - i];
    }
    address &= 0xffffffffffffull;
    return address == big || address == little;
}
void wcp_connect(void *device_manager, uint32_t r1, uint64_t address,
                 uint32_t function, uint32_t instance) {
#if WCP_V5
    if (g_handler && function == FUNCTION_MSG && g_hfp_up && !g_connected &&
        g_out_count < OUT_MAX && same_as_hfp(address)) {
        uint32_t now = now_ms();
        if (!g_out_count || now - g_out_ms >= OUT_GAP_MS) {
            g_out_count++;
            g_out_ms = now;
            g_out_pending = 1;
            Log(HL_OF(g_handler), WAA_LOG_LEVEL,
                "WCP_BT: outgoing SPP replaces message request #%u t=%u\n",
                g_out_count, now);
            r1 = FUNCTION_SPP;
            function = FUNCTION_SPP;
            instance = 0;
        }
    }
#endif
#ifdef WCP_HOSTTEST
    test_connect(device_manager, r1, address, function, instance);
#else
    ((connect_fn)WA_CONNECT_DEVICE)(device_manager, r1, address, function, instance);
#endif
#if !WCP_V5
    if (!g_handler || function == FUNCTION_SPP || !g_hfp_up || g_connected ||
        g_out_count >= OUT_MAX || !same_as_hfp(address))
        return;
    uint32_t now = now_ms();
    if (g_out_count && now - g_out_ms < OUT_GAP_MS)
        return;
    g_out_count++;
    g_out_ms = now;
    g_out_pending = 1;
    Log(HL_OF(g_handler), WAA_LOG_LEVEL,
        "WCP_BT: outgoing SPP request #%u after ConnectDevice function=0x%x t=%u\n",
        g_out_count, function, now);
#ifdef WCP_HOSTTEST
    test_connect(device_manager, FUNCTION_SPP, address, FUNCTION_SPP, 0);
#else
    ((connect_fn)WA_CONNECT_DEVICE)(device_manager, FUNCTION_SPP, address, FUNCTION_SPP, 0);
#endif
#endif
}
#endif

/* Freestanding helpers emitted by some clang versions. */
void __aeabi_memclr4(void *ptr, unsigned length) {
    volatile unsigned char *dest = ptr;
    while (length--)
        *dest++ = 0;
}
void __aeabi_memclr(void *ptr, unsigned length) { __aeabi_memclr4(ptr, length); }
void __aeabi_memclr8(void *ptr, unsigned length) { __aeabi_memclr4(ptr, length); }
void __aeabi_memcpy(void *ptr, const void *source, unsigned length) {
    volatile unsigned char *dest = ptr;
    const volatile unsigned char *src = source;
    while (length--)
        *dest++ = *src++;
}
void __aeabi_memcpy4(void *ptr, const void *source, unsigned length) {
    __aeabi_memcpy(ptr, source, length);
}
void __aeabi_memcpy8(void *ptr, const void *source, unsigned length) {
    __aeabi_memcpy(ptr, source, length);
}
