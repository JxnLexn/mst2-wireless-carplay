/* P0 transient pairing and encrypted control-channel core.
 * SRP-6a 3072/SHA-512 with the observed transient code, TLV8, HKDF,
 * and ChaCha20-Poly1305. The module has no socket or file operations.
 * Monocypher remains under its separate upstream license. */
#ifndef WCP_CORE_H
#define WCP_CORE_H

#include <stddef.h>
#include <stdint.h>

#define WCP_SRP_BYTES 384
#define WCP_SECRET_BYTES 64
#define WCP_FRAME_MAX 1024
#define WCP_FRAME_OVERHEAD 18


#define WCP_PAIR_CONTINUE 0
#define WCP_PAIR_DONE 1
#define WCP_PAIR_REJECT 2
#define WCP_PAIR_INVALID -1

typedef struct {
    int state;
    uint8_t salt[16];
    uint8_t b[32];
    uint8_t B[WCP_SRP_BYTES];
    uint8_t v[WCP_SRP_BYTES];
    uint8_t secret[WCP_SECRET_BYTES];
    uint32_t flags;
} wcp_pair_t;

typedef struct {
    uint8_t rx_key[32], tx_key[32];
    uint64_t rx_n, tx_n;
} wcp_chan_t;


typedef int (*wcp_rand_fn)(uint8_t *buf, size_t n);
/* Defaults to RAND_bytes; tests can inject deterministic randomness. */
void wcp_set_rand(wcp_rand_fn fn);

void wcp_pair_init(wcp_pair_t *p);
void wcp_pair_wipe(wcp_pair_t *p);


/* Process a pair-setup TLV8 body and write a reply to out.
 * Return CONTINUE, DONE, REJECT, or INVALID as defined above. */
int wcp_pair_handle(wcp_pair_t *p, const uint8_t *body, size_t n,
                    uint8_t *out, size_t cap, size_t *outn);


void wcp_chan_init(wcp_chan_t *c, const uint8_t secret[WCP_SECRET_BYTES]);
void wcp_chan_wipe(wcp_chan_t *c);


/* Number of encrypted output bytes required for n plaintext bytes. */
size_t wcp_chan_sealed_size(size_t n);


/* Seal plaintext into frames of up to WCP_FRAME_MAX bytes. */
size_t wcp_chan_seal(wcp_chan_t *c, const uint8_t *in, size_t n, uint8_t *out);


/* Open complete frames. Return 0 on success, -1 on invalid tag or length,
 * or -2 when the output buffer is too small. Incomplete input remains with
 * the caller; used and made report consumed and produced byte counts. */
int wcp_chan_open(wcp_chan_t *c, const uint8_t *in, size_t n, size_t *used,
                  uint8_t *out, size_t cap, size_t *made);

#endif
