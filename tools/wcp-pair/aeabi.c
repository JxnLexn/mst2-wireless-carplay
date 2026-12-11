/* ARM EABI memory clear helpers unavailable in the observed QNX libc. */
#include <stddef.h>
void *memset(void *d, int c, size_t n);
void __aeabi_memclr8(void *d, size_t n) { memset(d, 0, n); }
void __aeabi_memclr4(void *d, size_t n) { memset(d, 0, n); }
void __aeabi_memclr(void *d, size_t n) { memset(d, 0, n); }
