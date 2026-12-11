/* Host-only HIF shim for the synthetic V7b-1c probe test.
 * Macros call local fixture functions instead of fixed head-unit addresses. */
#ifndef WCP_TEST_HIF_H
#define WCP_TEST_HIF_H
#include <stdint.h>
#include <stddef.h>

void test_register_cmd(void *hl, uint32_t opcode, int kind, int group, const char *schema);
void test_update_cmd(void *hl, uint32_t opcode, int kind, const char *name, const char *fmt, int ms);
void test_register_handler(void *hl, uint32_t opcode, void *func);
void test_queue(void *hl, uint32_t code, uint32_t count, const void *params, char flag);
void test_log(void *obj, int level, const char *fmt, ...);
int test_ftime(void *t);
uint16_t *test_parse(uint16_t *out, void *hl, const uint8_t *buf, uint32_t len, uint32_t flag);
void *test_memcpy(void *dst, const void *src, uint32_t n); /* retained host shim declaration */

#define RegisterCmd test_register_cmd
#define UpdateCmd test_update_cmd
#define RegisterHandler test_register_handler
#define BuildAndQueueMessage test_queue
#define Log test_log
#define WAA_LOG_LEVEL 1
#define WA_FTIME ((uintptr_t)&test_ftime)
#define WA_PARSE ((uintptr_t)&test_parse)
#define WA_ASIP_PREFIX 0
#define HL_OF(handler) (*(void **)(handler))

struct hif_param {
    const void *ptr;
    uint16_t size;
    uint16_t pad;
};

/* Receive parameters and device hooks used by the V7b-1 host. */
struct test_pnode {
    const uint8_t *ptr;
    uint16_t size;
};
#define PA_PTR(node, i) (((const struct test_pnode *)(node))[i].ptr)
#define PA_SIZE(node, i) (((const struct test_pnode *)(node))[i].size)
static inline const uint8_t *pa_byte(const void *node, uint32_t count, uint32_t i) {
    return node && i < count && PA_SIZE(node, i) ? PA_PTR(node, i) : 0;
}
void test_connect(void *dm, uint32_t r1, uint64_t bdaddr, uint32_t function, uint32_t instance);
void test_disconnect(void *dm, uint32_t function, uint32_t instance);
#define WA_CONNECT_DEVICE ((uintptr_t)&test_connect)
/* Read-only access to the synthetic iap2.cfg fixture. */
int test_open(const char *path, int flags);
int test_read(int fd, void *buf, uint32_t n);
int test_close(int fd);
#define WA_OPEN ((uintptr_t)&test_open)
#define WA_READ ((uintptr_t)&test_read)
#define WA_CLOSE ((uintptr_t)&test_close)
#define WA_DISCONNECT_DEVICE ((uintptr_t)&test_disconnect)
/* Synthetic MFi device at /dev/i2c99; no OEM data. */
int test_devctl(int fd, int dcmd, void *data, uint32_t n, int *info);
int test_select(int nfds, void *r, void *w, void *e, void *tv);
#define WA_DEVCTL ((uintptr_t)&test_devctl)
#define WA_SELECT ((uintptr_t)&test_select)
#endif
