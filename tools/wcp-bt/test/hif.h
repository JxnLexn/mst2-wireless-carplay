/* Host replacement for hif.h used by the E0 adf2 simulator.
 * Macros call the simulator instead of fixed wireless-adapter addresses. */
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
void *test_memcpy(void *dst, const void *src, uint32_t n);
void test_connect(void *dm, uint32_t r1, uint64_t address, uint32_t function, uint32_t instance);
void test_disconnect(void *dm, uint32_t function, uint32_t instance);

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
struct test_pnode {
    const uint8_t *ptr;
    uint16_t size;
};
#define PA_PTR(node, index) (((const struct test_pnode *)(node))[index].ptr)
#define PA_SIZE(node, index) (((const struct test_pnode *)(node))[index].size)
static inline const uint8_t *pa_byte(const void *node, uint32_t count, uint32_t index) {
    return node && index < count && PA_SIZE(node, index) ? PA_PTR(node, index) : 0;
}
#endif
