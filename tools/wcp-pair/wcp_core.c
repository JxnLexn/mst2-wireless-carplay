/* P0 transient pairing core for the receiver. Uses SRP-6a, TLV8,
 * and a framed encrypted control channel. See wcp_core.h.
 * Monocypher remains under its separate upstream license. */
#include "wcp_core.h"
#include "third_party/monocypher/monocypher.h"
#include "third_party/monocypher/monocypher-ed25519.h"

#include <string.h>


typedef struct bignum_st BIGNUM;
typedef struct bignum_ctx BN_CTX;
BIGNUM *BN_new(void);
void BN_clear_free(BIGNUM *a);
BIGNUM *BN_bin2bn(const unsigned char *s, int len, BIGNUM *ret);
int BN_bn2bin(const BIGNUM *a, unsigned char *to);
int BN_num_bits(const BIGNUM *a);
BN_CTX *BN_CTX_new(void);
void BN_CTX_free(BN_CTX *c);
int BN_mod_exp(BIGNUM *r, const BIGNUM *a, const BIGNUM *p, const BIGNUM *m, BN_CTX *ctx);
int BN_mod_mul(BIGNUM *r, const BIGNUM *a, const BIGNUM *b, const BIGNUM *m, BN_CTX *ctx);
int BN_mod_add(BIGNUM *r, const BIGNUM *a, const BIGNUM *b, const BIGNUM *m, BN_CTX *ctx);
int BN_nnmod(BIGNUM *r, const BIGNUM *m, const BIGNUM *d, BN_CTX *ctx);
int RAND_bytes(unsigned char *buf, int num);

static const uint8_t N3072[WCP_SRP_BYTES] = {
    0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xc9, 0x0f, 0xda, 0xa2, 0x21, 0x68, 0xc2, 0x34,
    0xc4, 0xc6, 0x62, 0x8b, 0x80, 0xdc, 0x1c, 0xd1, 0x29, 0x02, 0x4e, 0x08, 0x8a, 0x67, 0xcc, 0x74,
    0x02, 0x0b, 0xbe, 0xa6, 0x3b, 0x13, 0x9b, 0x22, 0x51, 0x4a, 0x08, 0x79, 0x8e, 0x34, 0x04, 0xdd,
    0xef, 0x95, 0x19, 0xb3, 0xcd, 0x3a, 0x43, 0x1b, 0x30, 0x2b, 0x0a, 0x6d, 0xf2, 0x5f, 0x14, 0x37,
    0x4f, 0xe1, 0x35, 0x6d, 0x6d, 0x51, 0xc2, 0x45, 0xe4, 0x85, 0xb5, 0x76, 0x62, 0x5e, 0x7e, 0xc6,
    0xf4, 0x4c, 0x42, 0xe9, 0xa6, 0x37, 0xed, 0x6b, 0x0b, 0xff, 0x5c, 0xb6, 0xf4, 0x06, 0xb7, 0xed,
    0xee, 0x38, 0x6b, 0xfb, 0x5a, 0x89, 0x9f, 0xa5, 0xae, 0x9f, 0x24, 0x11, 0x7c, 0x4b, 0x1f, 0xe6,
    0x49, 0x28, 0x66, 0x51, 0xec, 0xe4, 0x5b, 0x3d, 0xc2, 0x00, 0x7c, 0xb8, 0xa1, 0x63, 0xbf, 0x05,
    0x98, 0xda, 0x48, 0x36, 0x1c, 0x55, 0xd3, 0x9a, 0x69, 0x16, 0x3f, 0xa8, 0xfd, 0x24, 0xcf, 0x5f,
    0x83, 0x65, 0x5d, 0x23, 0xdc, 0xa3, 0xad, 0x96, 0x1c, 0x62, 0xf3, 0x56, 0x20, 0x85, 0x52, 0xbb,
    0x9e, 0xd5, 0x29, 0x07, 0x70, 0x96, 0x96, 0x6d, 0x67, 0x0c, 0x35, 0x4e, 0x4a, 0xbc, 0x98, 0x04,
    0xf1, 0x74, 0x6c, 0x08, 0xca, 0x18, 0x21, 0x7c, 0x32, 0x90, 0x5e, 0x46, 0x2e, 0x36, 0xce, 0x3b,
    0xe3, 0x9e, 0x77, 0x2c, 0x18, 0x0e, 0x86, 0x03, 0x9b, 0x27, 0x83, 0xa2, 0xec, 0x07, 0xa2, 0x8f,
    0xb5, 0xc5, 0x5d, 0xf0, 0x6f, 0x4c, 0x52, 0xc9, 0xde, 0x2b, 0xcb, 0xf6, 0x95, 0x58, 0x17, 0x18,
    0x39, 0x95, 0x49, 0x7c, 0xea, 0x95, 0x6a, 0xe5, 0x15, 0xd2, 0x26, 0x18, 0x98, 0xfa, 0x05, 0x10,
    0x15, 0x72, 0x8e, 0x5a, 0x8a, 0xaa, 0xc4, 0x2d, 0xad, 0x33, 0x17, 0x0d, 0x04, 0x50, 0x7a, 0x33,
    0xa8, 0x55, 0x21, 0xab, 0xdf, 0x1c, 0xba, 0x64, 0xec, 0xfb, 0x85, 0x04, 0x58, 0xdb, 0xef, 0x0a,
    0x8a, 0xea, 0x71, 0x57, 0x5d, 0x06, 0x0c, 0x7d, 0xb3, 0x97, 0x0f, 0x85, 0xa6, 0xe1, 0xe4, 0xc7,
    0xab, 0xf5, 0xae, 0x8c, 0xdb, 0x09, 0x33, 0xd7, 0x1e, 0x8c, 0x94, 0xe0, 0x4a, 0x25, 0x61, 0x9d,
    0xce, 0xe3, 0xd2, 0x26, 0x1a, 0xd2, 0xee, 0x6b, 0xf1, 0x2f, 0xfa, 0x06, 0xd9, 0x8a, 0x08, 0x64,
    0xd8, 0x76, 0x02, 0x73, 0x3e, 0xc8, 0x6a, 0x64, 0x52, 0x1f, 0x2b, 0x18, 0x17, 0x7b, 0x20, 0x0c,
    0xbb, 0xe1, 0x17, 0x57, 0x7a, 0x61, 0x5d, 0x6c, 0x77, 0x09, 0x88, 0xc0, 0xba, 0xd9, 0x46, 0xe2,
    0x08, 0xe2, 0x4f, 0xa0, 0x74, 0xe5, 0xab, 0x31, 0x43, 0xdb, 0x5b, 0xfc, 0xe0, 0xfd, 0x10, 0x8e,
    0x4b, 0x82, 0xd1, 0x20, 0xa9, 0x3a, 0xd2, 0xca, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
};
static const uint8_t G5[1] = {5};
static const char USER[] = "Pair-Setup";
static const char USER_PIN[] = "Pair-Setup:3939";


enum { T_METHOD = 0, T_SALT = 2, T_PUBKEY = 3, T_PROOF = 4, T_STATE = 6, T_ERROR = 7, T_FLAGS = 19 };
#define ERR_AUTH 2

static int rand_default(uint8_t *buf, size_t n) { return RAND_bytes(buf, (int)n) == 1 ? 0 : -1; }
static wcp_rand_fn rnd = rand_default;
void wcp_set_rand(wcp_rand_fn fn) { rnd = fn ? fn : rand_default; }



static size_t minimal(const uint8_t *p, size_t n, const uint8_t **out)
{
    while (n > 1 && *p == 0) { p++; n--; }
    *out = p;
    return n;
}

static void h_min(crypto_sha512_ctx *c, const uint8_t *p, size_t n)
{
    const uint8_t *q;
    size_t m = minimal(p, n, &q);
    crypto_sha512_update(c, q, m);
}


static void bn_pad(const BIGNUM *a, uint8_t out[WCP_SRP_BYTES])
{
    int len = (BN_num_bits(a) + 7) / 8;
    memset(out, 0, WCP_SRP_BYTES);
    if (len > 0 && len <= WCP_SRP_BYTES) BN_bn2bin(a, out + WCP_SRP_BYTES - len);
}

static int ct_equal(const uint8_t *a, const uint8_t *b, size_t n)
{
    uint8_t d = 0;
    for (size_t i = 0; i < n; i++) d |= a[i] ^ b[i];
    return d == 0;
}



typedef struct { uint8_t *p; size_t cap, n; int bad; } tlv_out;

static void tlv_put(tlv_out *o, uint8_t t, const uint8_t *v, size_t n)
{
    do {
        size_t k = n > 255 ? 255 : n;
        if (o->n + 2 + k > o->cap) { o->bad = 1; return; }
        o->p[o->n++] = t;
        o->p[o->n++] = (uint8_t)k;
        if (k) memcpy(o->p + o->n, v, k);
        o->n += k; v += k; n -= k;
    } while (n > 0);
}

static void tlv_put1(tlv_out *o, uint8_t t, uint8_t v) { tlv_put(o, t, &v, 1); }


static int tlv_get(const uint8_t *d, size_t n, uint8_t t, uint8_t *out, size_t cap)
{
    size_t i = 0, len = 0;
    int found = 0, last = -1;
    while (i + 2 <= n) {
        uint8_t ty = d[i], k = d[i + 1];
        if (i + 2 + k > n) return -2;
        if (ty == t && (!found || last == t)) {
            if (len + k > cap) return -2;
            memcpy(out + len, d + i + 2, k);
            len += k;
            found = 1;
        } else if (ty == t) {
            return -2;
        }
        last = ty;
        i += 2 + k;
    }
    if (i != n) return -2;
    return found ? (int)len : -1;
}



void wcp_pair_init(wcp_pair_t *p) { memset(p, 0, sizeof *p); }
void wcp_pair_wipe(wcp_pair_t *p) { crypto_wipe(p, sizeof *p); }

static int srp_m2(wcp_pair_t *p)
{
    int ok = 0;
    uint8_t hpin[64], x[64], k[64], gpad[WCP_SRP_BYTES];
    crypto_sha512_ctx c;
    BN_CTX *ctx = BN_CTX_new();
    BIGNUM *N = BN_new(), *g = BN_new(), *bx = BN_new(), *v = BN_new(), *bk = BN_new(),
           *bb = BN_new(), *t1 = BN_new(), *t2 = BN_new(), *B = BN_new();
    if (!ctx || !N || !g || !bx || !v || !bk || !bb || !t1 || !t2 || !B) goto out;
    BN_bin2bn(N3072, WCP_SRP_BYTES, N);
    BN_bin2bn(G5, 1, g);

    do { if (rnd(p->salt, sizeof p->salt)) goto out; } while (p->salt[0] == 0);
    crypto_sha512(hpin, (const uint8_t *)USER_PIN, sizeof USER_PIN - 1);
    crypto_sha512_init(&c);
    crypto_sha512_update(&c, p->salt, sizeof p->salt);
    crypto_sha512_update(&c, hpin, 64);
    crypto_sha512_final(&c, x);
    BN_bin2bn(x, 64, bx);
    if (!BN_mod_exp(v, g, bx, N, ctx)) goto out;
    bn_pad(v, p->v);

    memset(gpad, 0, sizeof gpad);
    gpad[WCP_SRP_BYTES - 1] = 5;
    crypto_sha512_init(&c);
    crypto_sha512_update(&c, N3072, WCP_SRP_BYTES);
    crypto_sha512_update(&c, gpad, WCP_SRP_BYTES);
    crypto_sha512_final(&c, k);
    BN_bin2bn(k, 64, bk);

    for (;;) {
        if (rnd(p->b, sizeof p->b)) goto out;
        BN_bin2bn(p->b, sizeof p->b, bb);
        if (!BN_mod_mul(t1, bk, v, N, ctx)) goto out;
        if (!BN_mod_exp(t2, g, bb, N, ctx)) goto out;
        if (!BN_mod_add(B, t1, t2, N, ctx)) goto out;
        if (BN_num_bits(B) > 3064) break;
    }
    bn_pad(B, p->B);
    ok = 1;
out:
    crypto_wipe(x, sizeof x);
    BN_clear_free(N); BN_clear_free(g); BN_clear_free(bx); BN_clear_free(v); BN_clear_free(bk);
    BN_clear_free(bb); BN_clear_free(t1); BN_clear_free(t2); BN_clear_free(B);
    if (ctx) BN_CTX_free(ctx);
    return ok ? 0 : -1;
}


static int srp_m4(wcp_pair_t *p, const uint8_t *A, size_t alen, const uint8_t m1[64], uint8_t m2[64])
{
    int res = -1;
    uint8_t apad[WCP_SRP_BYTES], spad[WCP_SRP_BYTES], u[64], hn[64], hg[64], hx[64], hu[64], expect[64];
    crypto_sha512_ctx c;
    BN_CTX *ctx = BN_CTX_new();
    BIGNUM *N = BN_new(), *a = BN_new(), *am = BN_new(), *v = BN_new(), *bu = BN_new(),
           *bb = BN_new(), *t = BN_new(), *S = BN_new();
    if (!ctx || !N || !a || !am || !v || !bu || !bb || !t || !S) goto out;
    if (alen == 0 || alen > WCP_SRP_BYTES) { res = 0; goto out; }
    BN_bin2bn(N3072, WCP_SRP_BYTES, N);
    BN_bin2bn(A, (int)alen, a);
    if (!BN_nnmod(am, a, N, ctx)) goto out;
    if (BN_num_bits(am) == 0) { res = 0; goto out; }
    bn_pad(a, apad);

    crypto_sha512_init(&c);
    crypto_sha512_update(&c, apad, WCP_SRP_BYTES);
    crypto_sha512_update(&c, p->B, WCP_SRP_BYTES);
    crypto_sha512_final(&c, u);
    BN_bin2bn(u, 64, bu);
    if (BN_num_bits(bu) == 0) { res = 0; goto out; }

    BN_bin2bn(p->v, WCP_SRP_BYTES, v);
    BN_bin2bn(p->b, sizeof p->b, bb);
    if (!BN_mod_exp(t, v, bu, N, ctx)) goto out;
    if (!BN_mod_mul(t, am, t, N, ctx)) goto out;
    if (!BN_mod_exp(S, t, bb, N, ctx)) goto out;
    bn_pad(S, spad);

    uint8_t K[64];
    crypto_sha512_init(&c);
    h_min(&c, spad, WCP_SRP_BYTES);
    crypto_sha512_final(&c, K);

    crypto_sha512(hn, N3072, WCP_SRP_BYTES);
    crypto_sha512(hg, G5, 1);
    for (int i = 0; i < 64; i++) hx[i] = hn[i] ^ hg[i];
    crypto_sha512(hu, (const uint8_t *)USER, sizeof USER - 1);
    crypto_sha512_init(&c);
    h_min(&c, hx, 64);
    crypto_sha512_update(&c, hu, 64);
    h_min(&c, p->salt, sizeof p->salt);
    h_min(&c, apad, WCP_SRP_BYTES);
    h_min(&c, p->B, WCP_SRP_BYTES);
    crypto_sha512_update(&c, K, 64);
    crypto_sha512_final(&c, expect);
    if (!ct_equal(expect, m1, 64)) { res = 0; crypto_wipe(K, sizeof K); goto out; }

    crypto_sha512_init(&c);
    h_min(&c, apad, WCP_SRP_BYTES);
    crypto_sha512_update(&c, m1, 64);
    crypto_sha512_update(&c, K, 64);
    crypto_sha512_final(&c, m2);
    memcpy(p->secret, K, 64);
    crypto_wipe(K, sizeof K);
    res = 1;
out:
    crypto_wipe(spad, sizeof spad);
    BN_clear_free(N); BN_clear_free(a); BN_clear_free(am); BN_clear_free(v); BN_clear_free(bu);
    BN_clear_free(bb); BN_clear_free(t); BN_clear_free(S);
    if (ctx) BN_CTX_free(ctx);
    return res;
}

int wcp_pair_handle(wcp_pair_t *p, const uint8_t *body, size_t n,
                    uint8_t *out, size_t cap, size_t *outn)
{
    uint8_t st = 0, fl[4] = {0}, A[WCP_SRP_BYTES], m1[64], m2[64];
    tlv_out o = {out, cap, 0, 0};
    *outn = 0;
    if (tlv_get(body, n, T_STATE, &st, 1) != 1) return WCP_PAIR_INVALID;

    if (st == 1) {
        int fn = tlv_get(body, n, T_FLAGS, fl, sizeof fl);
        p->flags = fn > 0 ? (uint32_t)fl[0] | (uint32_t)fl[1] << 8 | (uint32_t)fl[2] << 16 | (uint32_t)fl[3] << 24 : 0;
        if (srp_m2(p)) return WCP_PAIR_INVALID;
        p->state = 2;
        tlv_put1(&o, T_STATE, 2);
        tlv_put(&o, T_SALT, p->salt, sizeof p->salt);
        tlv_put(&o, T_PUBKEY, p->B, WCP_SRP_BYTES);
        if (o.bad) return WCP_PAIR_INVALID;
        *outn = o.n;
        return WCP_PAIR_CONTINUE;
    }
    if (st == 3 && p->state == 2) {
        int an = tlv_get(body, n, T_PUBKEY, A, sizeof A);
        int mn = tlv_get(body, n, T_PROOF, m1, sizeof m1);
        int r = (an > 0 && mn == 64) ? srp_m4(p, A, (size_t)an, m1, m2) : 0;
        if (r < 0) return WCP_PAIR_INVALID;
        tlv_put1(&o, T_STATE, 4);
        if (r == 1) {
            tlv_put(&o, T_PROOF, m2, 64);
            p->state = 4;
        } else {
            tlv_put1(&o, T_ERROR, ERR_AUTH);
            p->state = 0;
        }
        crypto_wipe(p->b, sizeof p->b);
        if (o.bad) return WCP_PAIR_INVALID;
        *outn = o.n;
        return r == 1 ? WCP_PAIR_DONE : WCP_PAIR_REJECT;
    }
    tlv_put1(&o, T_STATE, (uint8_t)(st ? st + 1 : 2));
    tlv_put1(&o, T_ERROR, ERR_AUTH);
    *outn = o.bad ? 0 : o.n;
    return o.bad ? WCP_PAIR_INVALID : WCP_PAIR_REJECT;
}



static const char SALT[] = "Control-Salt";
static const char INFO_W[] = "Control-Write-Encryption-Key";
static const char INFO_R[] = "Control-Read-Encryption-Key";

void wcp_chan_init(wcp_chan_t *c, const uint8_t secret[WCP_SECRET_BYTES])
{
    memset(c, 0, sizeof *c);
    crypto_sha512_hkdf(c->rx_key, 32, secret, WCP_SECRET_BYTES, (const uint8_t *)SALT, sizeof SALT - 1,
                       (const uint8_t *)INFO_W, sizeof INFO_W - 1);
    crypto_sha512_hkdf(c->tx_key, 32, secret, WCP_SECRET_BYTES, (const uint8_t *)SALT, sizeof SALT - 1,
                       (const uint8_t *)INFO_R, sizeof INFO_R - 1);
}

void wcp_chan_wipe(wcp_chan_t *c) { crypto_wipe(c, sizeof *c); }

static void nonce12(uint8_t n[12], uint64_t ctr)
{
    memset(n, 0, 4);
    for (int i = 0; i < 8; i++) n[4 + i] = (uint8_t)(ctr >> (8 * i));
}

size_t wcp_chan_sealed_size(size_t n)
{
    size_t frames = n ? (n + WCP_FRAME_MAX - 1) / WCP_FRAME_MAX : 0;
    return n + frames * WCP_FRAME_OVERHEAD;
}

size_t wcp_chan_seal(wcp_chan_t *c, const uint8_t *in, size_t n, uint8_t *out)
{
    size_t w = 0;
    while (n > 0) {
        size_t k = n > WCP_FRAME_MAX ? WCP_FRAME_MAX : n;
        uint8_t nonce[12];
        crypto_aead_ctx a;
        out[w] = (uint8_t)k;
        out[w + 1] = (uint8_t)(k >> 8);
        nonce12(nonce, c->tx_n++);
        crypto_aead_init_ietf(&a, c->tx_key, nonce);
        crypto_aead_write(&a, out + w + 2, out + w + 2 + k, out + w, 2, in, k);
        crypto_wipe(&a, sizeof a);
        w += k + WCP_FRAME_OVERHEAD;
        in += k;
        n -= k;
    }
    return w;
}

int wcp_chan_open(wcp_chan_t *c, const uint8_t *in, size_t n, size_t *used,
                  uint8_t *out, size_t cap, size_t *made)
{
    size_t r = 0, w = 0;
    *used = *made = 0;
    while (n - r >= 2) {
        size_t k = (size_t)in[r] | (size_t)in[r + 1] << 8;
        if (k > WCP_FRAME_MAX) return -1;
        if (n - r < k + WCP_FRAME_OVERHEAD) break;
        if (cap - w < k) { *used = r; *made = w; return w ? 0 : -2; }
        uint8_t nonce[12];
        crypto_aead_ctx a;
        nonce12(nonce, c->rx_n);
        crypto_aead_init_ietf(&a, c->rx_key, nonce);
        int bad = crypto_aead_read(&a, out + w, in + r + 2 + k, in + r, 2, in + r + 2, k);
        crypto_wipe(&a, sizeof a);
        if (bad) { *used = r; *made = w; return -1; }
        c->rx_n++;
        r += k + WCP_FRAME_OVERHEAD;
        w += k;
    }
    *used = r;
    *made = w;
    return 0;
}
