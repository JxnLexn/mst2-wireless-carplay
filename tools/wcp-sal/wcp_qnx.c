/* QNX 6.5 SAL integration prototype for the P0254T binary. Historical snapshot. */
#include "wcp_s.h"

typedef unsigned int size_t;
typedef int ssize_t;
typedef unsigned int u32;

extern void *dlsym(void *, const char *);
extern char *_cmdname(char *);
extern int open(const char *, int, ...);
extern ssize_t read(int, void *, size_t);
extern ssize_t write(int, const void *, size_t);
extern int access(const char *, int);
extern int unsetenv(const char *);
extern void *mmap64(void *, size_t, int, int, int, long long);
extern int mprotect(void *, size_t, int);
extern int msync(void *, size_t, int);
extern int *__get_errno_ptr(void);
extern int clock_gettime(int, void *);

#define RTLD_DEFAULT ((void *)-2)
#define RTLD_NEXT    ((void *)-3)
#define O_RDONLY  0
#define O_WRONLY  1
#define O_APPEND  0x0008
#define O_CREAT   0x0100
#define PROT_READ  0x100
#define PROT_WRITE 0x200
#define PROT_EXEC  0x400
#define MAP_PRIVATE 0x2
#define MAP_FIXED   0x10
#define MAP_ANON    0x80000
#define MS_INVALIDATE_ICACHE 0x1000000
#define LDR_PC_PC_M4 0xe51ff004u
#define AF_INET  2
#define AF_INET6 24
#define SHUT_RDWR 2

#define CONF_PATH "/tsd/var/wcp-pair/conf"
#define LOG_PATH  "/tsd/var/wcp-pair/log"
#define EXE_NAME  "tsd.mibstd2.sal.main"


#define A_R        0x18a348u
#define A_G        0x1871ccu
#define A_A        0x187164u
#define F_INITIAP2 0x187958u
#define V_IAP2PATH 0x36ffd0u
#define F_CPS_CTOR 0x15224cu
#define F_DEVDISC  0x152420u
#define F_STOP     0x1524f0u
#define V_CPS_G    0x36feb0u
#define V_CPS_Q    0x36feb4u
#define F_CS_CTOR  0x1526e0u
#define F_HMI      0x153d9cu
#define V_CS_G     0x36fef8u
#define V_CS_Q     0x36fefcu
#define O_STATE    0x5d8u
#define O_EAP      0x538u


static const u32 SITES[][4] = {
    { 0x100000u, 0x464c457fu, 0, 0 },
    { A_R,        0xe1a0c00du, 0xe92dd8f0u, 0xe59f40bcu },
    { A_G,        0xe1a0c00du, 0xe92dd8f0u, 0xe24cb004u },
    { A_A,        0xe1a0c00du, 0xe3a02000u, 0xe92dd830u },
    { F_INITIAP2, 0xe1a0c00du, 0xe92dddf0u, 0xe59f5154u },
    { F_CPS_CTOR, 0xe59f3018u, 0xe59f2018u, 0xe08f3003u },
    { F_DEVDISC,  0xe1a0c00du, 0xe92dd870u, 0xe24cb004u },
    { F_DEVDISC + 0x20u, 0xeb007d9au, 0, 0 },
    { F_STOP,     0xe1a0c00du, 0xe92dd870u, 0xe24cb004u },
    { F_STOP + 0x20u,    0xeb007dc0u, 0, 0 },
    { F_CS_CTOR,  0xe59fc048u, 0xe59f3048u, 0xe08fc00cu },
    { F_HMI,      0xe1a0c00du, 0xe92dd9f0u, 0xe24cb004u },
};
#define NSITES ((int)(sizeof SITES / sizeof SITES[0]))

static struct wcp_cfg cfg;
static int active;
static int log_fd = -1;
static int (*real_close)(int);
static int (*real_accept)(int, void *, unsigned *);
static int (*p_getsockname)(int, void *, unsigned *);
static int (*p_shutdown)(int, int);
static unsigned (*p_if_nametoindex)(const char *);



static size_t slen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }

static void log_line(const char *msg)
{
    char b[200];
    struct { long s, ns; } t;
    unsigned a[2];
    int n;
    if (log_fd < 0) return;
    clock_gettime(0, &t);
    a[0] = (unsigned)t.s; a[1] = (unsigned)(t.ns / 1000000);
    n = wcp_fmt(b, sizeof b - 2, "%u.", a, 1);
    b[n++] = (char)('0' + a[1] / 100); b[n++] = (char)('0' + a[1] / 10 % 10);
    b[n++] = (char)('0' + a[1] % 10); b[n++] = ' ';
    while (*msg && n < (int)sizeof b - 2) b[n++] = *msg++;
    b[n++] = '\n';
    write(log_fd, b, (size_t)n);
}

static void logu(const char *fmt, unsigned a0, unsigned a1, unsigned a2)
{
    char b[160];
    unsigned a[3];
    a[0] = a0; a[1] = a1; a[2] = a2;
    wcp_fmt(b, sizeof b, fmt, a, 3);
    log_line(b);
}



static u32 cs_obj[8];
static u32 cps_obj[2];
static volatile int cs_ok, cps_ok;

static int queue_ready(u32 guard, u32 fn)
{
    return (*(volatile u32 *)guard & 1u) && *(volatile u32 *)fn != 0;
}

static void *get_cs(void)
{
    if (!cs_ok && queue_ready(V_CS_G, V_CS_Q)) {
        ((void (*)(void *, void *))F_CS_CTOR)(cs_obj, (void *)V_CS_Q);
        cs_ok = 1;
    }
    return cs_ok ? cs_obj : 0;
}

static void *get_cps(void)
{
    if (!cps_ok && queue_ready(V_CPS_G, V_CPS_Q)) {
        ((void (*)(void *, void *))F_CPS_CTOR)(cps_obj, (void *)V_CPS_Q);
        cps_ok = 1;
    }
    return cps_ok ? cps_obj : 0;
}

static void op_hmi(unsigned id, int state, int method)
{
    void *o = get_cs();
    logu("hmi: state %u method %u ready=%u", (unsigned)state, (unsigned)method, o != 0);
    if (o) ((void (*)(void *, unsigned, int, int))F_HMI)(o, id, state, method);
}

static void op_devdisc(void)
{
    void *o = get_cps();
    logu("mgr: deviceDisconnected ready=%u", o != 0, 0, 0);
    if (o) ((void (*)(void *))F_DEVDISC)(o);
}

static void op_stop(void)
{
    void *o = get_cps();
    logu("mgr: requestStopIAP2Connection ready=%u", o != 0, 0, 0);
    if (o) ((void (*)(void *))F_STOP)(o);
}

static void op_init(void *mgr)
{
    ((void (*)(void *, const void *))F_INITIAP2)(mgr, (const void *)V_IAP2PATH);
    logu("mgr: requestInitIAP2Connection returned, eap0=%u", *(void *volatile *)((char *)mgr + O_EAP) == 0, 0, 0);
}

static int op_state(void *mgr) { return *(volatile int *)((char *)mgr + O_STATE); }
static int op_eap0(void *mgr) { return *(void *volatile *)((char *)mgr + O_EAP) == 0; }
static int op_usb(void) { return access("/dev/usb/iAP2", 0) == 0; }
static void op_shut(int fd) { if (p_shutdown) p_shutdown(fd, SHUT_RDWR); }

static const struct wcp_ops ops = {
    op_hmi, op_devdisc, op_stop, op_init, op_state, op_eap0, op_usb, op_shut, log_line
};



static u32 *tramp;

__attribute__((visibility("hidden"), used)) u32 wcp_pre_R(void *m) { wcp_hook_R(m); return (u32)(tramp + 0); }
__attribute__((visibility("hidden"), used)) u32 wcp_pre_G(void *m) { wcp_hook_G(m); return (u32)(tramp + 4); }
__attribute__((visibility("hidden"), used)) u32 wcp_pre_A(void *m) { wcp_hook_A(m); return (u32)(tramp + 8); }


#define STUB(N) \
    ".globl wcp_stub_" #N "\n.hidden wcp_stub_" #N "\n.type wcp_stub_" #N ", %function\n" \
    "wcp_stub_" #N ":\n" \
    "  push {r0, r1, r2, r3, ip, lr}\n" \
    "  bl wcp_pre_" #N "\n" \
    "  str r0, [sp, #16]\n" \
    "  pop {r0, r1, r2, r3, ip, lr}\n" \
    "  bx ip\n"
__asm__(".text\n.arm\n.align 2\n" STUB(R) STUB(G) STUB(A));
extern char wcp_stub_R[] __attribute__((visibility("hidden")));
extern char wcp_stub_G[] __attribute__((visibility("hidden")));
extern char wcp_stub_A[] __attribute__((visibility("hidden")));

static int sites_ok(void)
{
    int i, k;
    for (i = 0; i < NSITES; i++)
        for (k = 1; k < 4; k++) {
            u32 a = SITES[i][0] + 4u * (u32)(k - 1);
            if ((k > 1 && !SITES[i][k]) ) continue;
            if (*(volatile u32 *)a != SITES[i][k]) {
                logu("patch: word differs at %x: %x", a, *(volatile u32 *)a, 0);
                return 0;
            }
        }
    return 1;
}

static u32 pagebuf[1024];


static int patch_page(u32 page, const u32 *addrs, const u32 *targets, int n)
{
    u32 *p = (u32 *)page, *q;
    int k, rc;
    for (k = 0; k < 1024; k++) pagebuf[k] = p[k];
    q = mmap64((void *)page, 0x1000, PROT_READ | PROT_WRITE | PROT_EXEC,
               MAP_PRIVATE | MAP_ANON | MAP_FIXED, -1, 0);
    if (q != p) {
        logu("patch: mmap(fixed) %x failed errno=%u", page, (unsigned)*__get_errno_ptr(), 0);
        return 0;
    }
    for (k = 0; k < 1024; k++) p[k] = pagebuf[k];
    for (k = 0; k < n; k++) {
        u32 *t = (u32 *)addrs[k];
        t[0] = LDR_PC_PC_M4;
        t[1] = targets[k];
    }
    rc = mprotect((void *)page, 0x1000, PROT_READ | PROT_EXEC);
    if (rc) logu("patch: mprotect(rx) %x errno=%u", page, (unsigned)*__get_errno_ptr(), 0);
    msync((void *)page, 0x1000, MS_INVALIDATE_ICACHE);
    for (k = 0; k < 1024; k++) {
        u32 a = page + 4u * (u32)k;
        int hooked = 0, j;
        for (j = 0; j < n; j++) if (a == addrs[j] || a == addrs[j] + 4u) hooked = 1;
        if (!hooked && p[k] != pagebuf[k]) { logu("patch: copied page differs at %x", a, 0, 0); return 0; }
    }
    return 1;
}

static int install_hooks(void)
{
    static const u32 site[3] = { A_R, A_G, A_A };
    u32 stub[3];
    int i, ok;
    stub[0] = (u32)wcp_stub_R; stub[1] = (u32)wcp_stub_G; stub[2] = (u32)wcp_stub_A;
    tramp = mmap64(0, 0x1000, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANON, -1, 0);
    if (tramp == (void *)-1) { logu("patch: trampoline errno=%u", (unsigned)*__get_errno_ptr(), 0, 0); return 0; }
    for (i = 0; i < 3; i++) {
        u32 *t = (u32 *)site[i];
        tramp[4 * i + 0] = t[0];
        tramp[4 * i + 1] = t[1];
        tramp[4 * i + 2] = LDR_PC_PC_M4;
        tramp[4 * i + 3] = site[i] + 8u;
    }
    mprotect(tramp, 0x1000, PROT_READ | PROT_EXEC);
    msync(tramp, 0x1000, MS_INVALIDATE_ICACHE);
    {
        u32 a[1], t[1];
        a[0] = A_R; t[0] = stub[0];
        ok = patch_page(A_R & ~0xfffu, a, t, 1);
    }
    if (ok) {
        u32 a[2], t[2];
        a[0] = A_G; t[0] = stub[1]; a[1] = A_A; t[1] = stub[2];
        ok = patch_page(A_G & ~0xfffu, a, t, 2);
    }
    logu("patch: R=%x G=%x A=%x", ((u32 *)A_R)[0], ((u32 *)A_G)[0], ((u32 *)A_A)[0]);
    return ok;
}



static int is_w(int fd)
{
    unsigned char sa[128];
    unsigned len = sizeof sa, port;
    int i;
    if (!p_getsockname || p_getsockname(fd, sa, &len) != 0 || len < 8) return 0;
    port = (unsigned)sa[2] << 8 | sa[3];
    if (port != cfg.port) return 0;
    if (sa[1] == AF_INET) {
        u32 a = (u32)sa[4] << 24 | (u32)sa[5] << 16 | (u32)sa[6] << 8 | sa[7];
        return a == cfg.wlan_addr;
    }
    if (sa[1] == AF_INET6 && len >= 28) {
        const unsigned char *x = sa + 8;
        int mapped = 1;
        for (i = 0; i < 10; i++) if (x[i]) mapped = 0;
        if (mapped && x[10] == 0xff && x[11] == 0xff) {
            u32 a = (u32)x[12] << 24 | (u32)x[13] << 16 | (u32)x[14] << 8 | x[15];
            return a == cfg.wlan_addr;
        }
        if (x[0] == 0xfe && (x[1] & 0xc0) == 0x80 && p_if_nametoindex) {
            unsigned scope = (unsigned)sa[24] | (unsigned)sa[25] << 8 | (unsigned)sa[26] << 16 | (unsigned)sa[27] << 24;
            unsigned want = p_if_nametoindex(cfg.wlan_if);
            if (!scope) scope = (unsigned)x[2] << 8 | x[3];
            return want && scope == want;
        }
    }
    return 0;
}

__attribute__((visibility("default"))) int accept(int s, void *addr, unsigned *alen)
{
    int fd;
    if (!real_accept) real_accept = (int (*)(int, void *, unsigned *))dlsym(RTLD_NEXT, "accept");
    if (!real_accept) return -1;
    fd = real_accept(s, addr, alen);
    if (fd >= 0 && active && cfg.sal) {
        int w = is_w(fd);
        if (w) logu("accept: W fd=%u", (unsigned)fd, 0, 0);
        wcp_on_accept(fd, w);
    }
    return fd;
}

__attribute__((visibility("default"))) int close(int fd)
{
    if (!real_close) real_close = (int (*)(int))dlsym(RTLD_NEXT, "close");
    if (active) wcp_on_close(fd);
    return real_close ? real_close(fd) : -1;
}



static int ends_with(const char *s, int n, const char *suf)
{
    int m = (int)slen(suf), i;
    while (n > 0 && (s[n - 1] == 0 || s[n - 1] == '\n')) n--;
    if (n < m) return 0;
    for (i = 0; i < m; i++) if (s[n - m + i] != suf[i]) return 0;
    return n == m || s[n - m - 1] == '/';
}

static int read_file(const char *path, char *buf, int cap)
{
    int fd = open(path, O_RDONLY), n = 0, r;
    if (fd < 0) return -1;
    while (n < cap && (r = (int)read(fd, buf + n, (size_t)(cap - n))) > 0) n += r;
    real_close(fd);
    return n;
}

__attribute__((constructor)) static void wcp_ctor(void)
{
    static char buf[4096];
    int n;
    real_close = (int (*)(int))dlsym(RTLD_NEXT, "close");
    if (!real_close) return;

    {
        const char *p = _cmdname(0);
        n = p ? (int)slen(p) : 0;
        if (n <= 0 || n >= (int)sizeof buf || !ends_with(p, n, EXE_NAME)) return;
    }
    unsetenv("LD_PRELOAD");

    log_fd = open(LOG_PATH, O_WRONLY | O_CREAT | O_APPEND, 0644);
    wcp_cfg_default(&cfg);
    n = read_file(CONF_PATH, buf, sizeof buf);
    if (n > 0) wcp_cfg_parse(&cfg, buf, n);
    log_line("wcp_s: loaded in " EXE_NAME);

    p_getsockname = (int (*)(int, void *, unsigned *))dlsym(RTLD_DEFAULT, "getsockname");
    p_shutdown = (int (*)(int, int))dlsym(RTLD_DEFAULT, "shutdown");
    p_if_nametoindex = (unsigned (*)(const char *))dlsym(RTLD_DEFAULT, "if_nametoindex");

    if (!sites_ok()) { log_line("wcp_s: bytes differ, patch disabled"); cfg.patch = cfg.sal = 0; return; }
    log_line("wcp_s: bytes checked");
    if (!cfg.patch) cfg.sal = 0;
    if (cfg.sal && (!p_getsockname || !p_shutdown)) { log_line("wcp_s: socket functions missing"); cfg.sal = 0; }
    if (cfg.patch && !install_hooks()) { log_line("wcp_s: patch failed"); cfg.sal = 0; }
    wcp_init(&ops, &cfg);
    active = 1;
}
