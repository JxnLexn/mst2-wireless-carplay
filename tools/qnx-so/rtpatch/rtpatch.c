/* Runtime patch from a preloaded library on QNX 6.5 ARM.
 * Test an ET_EXEC text patch and trampoline to the original function.
 * RTPATCH_M: 1 = mprotect (default), 2 = /proc/self/as,
 * 3 = private page replacement (mmap MAP_FIXED).
 * Print through write(1, ...) only. */
typedef unsigned int size_t;
extern int write(int, const void *, size_t);
extern void *dlsym(void *, const char *);
extern int mprotect(void *, size_t, int);
extern int msync(void *, size_t, int);
extern void *mmap64(void *, size_t, int, int, int, long long);
extern int *__get_errno_ptr(void);
extern int open(const char *, int, ...);
extern long lseek(int, long, int);
extern int close(int);
extern char *getenv(const char *);

#define PROT_READ  0x100
#define PROT_WRITE 0x200
#define PROT_EXEC  0x400
#define MAP_PRIVATE 0x2
#define MAP_ANON   0x80000
#define MAP_FIXED  0x10
#define O_RDWR     2
#define MS_INVALIDATE_ICACHE 0x1000000
#define RTLD_DEFAULT ((void *)-2)
#define LDR_PC_PC_M4 0xe51ff004u   /* ldr pc, [pc, #-4] */

static void out(const char *s) { size_t n = 0; while (s[n]) n++; write(1, s, n); }
static void hex(const char *k, unsigned v)
{
    char b[12]; int i;
    out(k); b[0] = '0'; b[1] = 'x';
    for (i = 0; i < 8; i++) b[2 + i] = "0123456789abcdef"[(v >> (28 - 4 * i)) & 15];
    b[10] = '\n'; b[11] = 0; out(b);
}

static int (*tramp)(int);
static int hook(int x) { return tramp(x) + 1000; }

__attribute__((constructor)) static void rtpatch_init(void)
{
    unsigned *t = dlsym(RTLD_DEFAULT, "target");
    unsigned *tr, page, len;
    int rc;
    hex("rtpatch: target=", (unsigned)t);
    if (!t) { out("rtpatch: target not found\n"); return; }
    hex("rtpatch: old[0]=", t[0]);
    hex("rtpatch: old[1]=", t[1]);

    tr = mmap64(0, 0x3000, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANON, -1, 0);
    hex("rtpatch: trampoline=", (unsigned)tr);
    if (tr == (void *)-1) { hex("rtpatch: mmap errno=", *__get_errno_ptr()); return; }
    tr[0] = t[0]; tr[1] = t[1]; tr[2] = LDR_PC_PC_M4; tr[3] = (unsigned)(t + 2);
    rc = msync(tr, 16, MS_INVALIDATE_ICACHE);
    hex("rtpatch: msync(trampolin)=", (unsigned)rc);
    tramp = (int (*)(int))tr;

    /* Replace only text pages touched by the patch words, never data pages. */
    page = (unsigned)t & ~0xfffu;
    len = (((unsigned)t + 7) & ~0xfffu) - page + 0x1000;
    {
        const char *m = getenv("RTPATCH_M");
        unsigned replacement[2];
        int meth = (m && m[0] >= '1' && m[0] <= '3') ? m[0] - '0' : 1;
        replacement[0] = LDR_PC_PC_M4; replacement[1] = (unsigned)hook;
        hex("rtpatch: method=", (unsigned)meth);
        if (meth == 1) {
            rc = mprotect((void *)page, len, PROT_READ | PROT_WRITE | PROT_EXEC);
            hex("rtpatch: mprotect(rwx)=", (unsigned)rc);
            if (rc) { hex("rtpatch: errno=", *__get_errno_ptr());
                rc = mprotect((void *)page, len, PROT_READ | PROT_WRITE);
                hex("rtpatch: mprotect(rw)=", (unsigned)rc);
                if (rc) { hex("rtpatch: errno=", *__get_errno_ptr()); return; } }
            t[0] = replacement[0]; t[1] = replacement[1];
            rc = mprotect((void *)page, len, PROT_READ | PROT_EXEC);
            hex("rtpatch: mprotect(rx)=", (unsigned)rc);
        } else if (meth == 2) {
            int fd = open("/proc/self/as", O_RDWR);
            hex("rtpatch: open(as)=", (unsigned)fd);
            if (fd < 0) { hex("rtpatch: errno=", *__get_errno_ptr()); return; }
            rc = (int)lseek(fd, (long)t, 0);
            hex("rtpatch: lseek=", (unsigned)rc);
            rc = write(fd, replacement, 8);
            hex("rtpatch: write(as)=", (unsigned)rc);
            if (rc != 8) hex("rtpatch: errno=", *__get_errno_ptr());
            close(fd);
            if (rc != 8) return;
        } else {
            unsigned *buf = tr + 64, *p = (unsigned *)page, *q;
            unsigned k;
            for (k = 0; k < len / 4; k++) buf[k] = p[k];
            q = mmap64((void *)page, len, PROT_READ | PROT_WRITE | PROT_EXEC,
                       MAP_PRIVATE | MAP_ANON | MAP_FIXED, -1, 0);
            hex("rtpatch: mmap(fixed)=", (unsigned)q);
            if (q != p) { hex("rtpatch: errno=", *__get_errno_ptr()); return; }
            for (k = 0; k < len / 4; k++) p[k] = buf[k];
            t[0] = replacement[0]; t[1] = replacement[1];
            rc = mprotect((void *)page, len, PROT_READ | PROT_EXEC);
            hex("rtpatch: mprotect(rx)=", (unsigned)rc);
        }
    }
    rc = msync(t, 8, MS_INVALIDATE_ICACHE);
    hex("rtpatch: msync(target)=", (unsigned)rc);
    hex("rtpatch: new[0]=", t[0]);
    hex("rtpatch: new[1]=", t[1]);
    out("rtpatch: patch installed\n");
}
