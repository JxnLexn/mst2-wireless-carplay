/* QEMU SAL simulator for Phase S tests T2 and T3. */
typedef unsigned int size_t;
typedef unsigned int u32;
#include <pthread.h>

extern int write(int, const void *, size_t);
extern int read(int, void *, size_t);
extern int open(const char *, int, ...);
extern int close(int);
extern int unlink(const char *);
extern int usleep(unsigned);
extern void *mmap64(void *, size_t, int, int, int, long long);
extern int socket(int, int, int);
extern int bind(int, const void *, unsigned);
extern int listen(int, int);
extern int connect(int, const void *, unsigned);
extern int accept(int, void *, unsigned *);
extern int recv(int, void *, size_t, int);
extern int setsockopt(int, int, int, const void *, unsigned);
extern char *getenv(const char *);
extern char *_cmdname(char *);

#define PROT_READ  0x100
#define PROT_WRITE 0x200
#define MAP_PRIVATE 0x2
#define MAP_FIXED   0x10
#define MAP_ANON    0x80000
#define AF_INET 2
#define SOCK_STREAM 1
#define SOL_SOCKET 0xffff
#define SO_RCVTIMEO 0x1006
#define SO_REUSEADDR 0x4
#define MSG_DONTWAIT 0x80

#define LOG_PATH "/tsd/var/wcp-pair/log"
#define O_STATE 0x5d8
#define O_EAP   0x538

extern void sim_A_entry(void *);
extern void sim_G_entry(void *);
extern void sim_R_entry(void *);

static int ok, fail;
static char mgr[0x600] __attribute__((aligned(8)));
static volatile int *const st = (volatile int *)(mgr + O_STATE);
static void *volatile *const eap = (void *volatile *)(mgr + O_EAP);


static size_t slen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
static void out(const char *s) { write(1, s, slen(s)); }
static void outu(unsigned v)
{
    char b[12]; int i = 11; b[i] = 0;
    do { b[--i] = (char)('0' + v % 10); v /= 10; } while (v);
    out(b + i);
}
static void check(int c, const char *name)
{
    if (c) { ok++; out("@@OK "); } else { fail++; out("@@FAIL "); }
    out(name); out("\n");
}


static pthread_mutex_t mx;
static pthread_cond_t cv;
static volatile int n_r, n_g, n_a, n_init, n_stop, n_devdisc, n_crash, n_cps, n_cs, bad_obj, bad_path;
static volatile int hmi_last_state, hmi_last_method, n_hmi, hmi_respond = 1;
static char hmi_seq[64];
static volatile int hmi_seq_n;


enum { EV_START = 1, EV_DEVDISC, EV_STOP, EV_CREATED, EV_FINAL };
static int q[32], qh, qt;

static void post(int ev)
{
    pthread_mutex_lock(&mx);
    q[qt++ & 31] = ev;
    pthread_cond_broadcast(&cv);
    pthread_mutex_unlock(&mx);
}

static void *manager(void *arg)
{
    (void)arg;
    for (;;) {
        int ev;
        pthread_mutex_lock(&mx);
        while (qh == qt) pthread_cond_wait(&cv, &mx);
        ev = q[qh++ & 31];
        pthread_mutex_unlock(&mx);
        switch (ev) {
        case EV_START:   sim_R_entry(mgr); break;
        case EV_CREATED: sim_G_entry(mgr); break;
        case EV_FINAL:   sim_A_entry(mgr); break;
        case EV_STOP:    *eap = 0; break;
        case EV_DEVDISC:
            if (*st == 2) *st = 1;
            else if (*st == 3) post(EV_FINAL);
            break;
        }
    }
    return 0;
}


void sim_cps_ctor(u32 *o, u32 q0) { n_cps++; o[0] = 0xc95; o[1] = q0; if (q0 != 0x36feb4) bad_obj++; }
void sim_cs_ctor(u32 *o, u32 q0)  { n_cs++; o[0] = 0xc5; o[7] = q0; if (q0 != 0x36fefc) bad_obj++; }
void sim_devdisc(u32 *o) { n_devdisc++; if (o[1] != 0x36feb4) bad_obj++; post(EV_DEVDISC); }
void sim_stop(u32 *o)    { n_stop++; if (o[1] != 0x36feb4) bad_obj++; post(EV_STOP); }
void sim_hmi(u32 *o, unsigned id, int state, int method)
{
    if (o[7] != 0x36fefc || id != 4711) bad_obj++;
    n_hmi++; hmi_last_state = state; hmi_last_method = method;
    if (hmi_seq_n < 60) hmi_seq[hmi_seq_n++] = (char)('0' + state);
    if (state == 3 && hmi_respond) post(EV_START);
}
void sim_R(char *m)    { if (m != mgr) bad_obj++; n_r++; *st = 2; }
void sim_G(char *m)
{
    if (m != mgr) bad_obj++;
    n_g++;
    if (!*eap) { n_crash++; return; }
    *st = 3;
}
void sim_A(char *m)    { if (m != mgr) bad_obj++; n_a++; *st = 1; }
void sim_init(char *m, const char *path)
{
    if (m != mgr) bad_obj++;
    if ((u32)path != 0x36ffd0 || path[0] != '/' || path[5] != 'u') bad_path++;
    n_init++; *eap = (void *)0xea9;
}


struct sin { unsigned char len, fam; unsigned char port[2]; unsigned char addr[4]; unsigned char z[8]; };

static void sa(struct sin *s, unsigned port)
{
    int i;
    for (i = 0; i < 8; i++) s->z[i] = 0;
    s->len = 16; s->fam = AF_INET; s->port[0] = (unsigned char)(port >> 8); s->port[1] = (unsigned char)port;
    s->addr[0] = 127; s->addr[1] = 0; s->addr[2] = 0; s->addr[3] = 1;
}

static int listener(unsigned port)
{
    struct sin s; int one = 1, fd = socket(AF_INET, SOCK_STREAM, 0);
    sa(&s, port);
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    if (bind(fd, &s, sizeof s) || listen(fd, 4)) return -1;
    return fd;
}

static int client(unsigned port)
{
    struct sin s; int fd = socket(AF_INET, SOCK_STREAM, 0);
    sa(&s, port);
    return connect(fd, &s, sizeof s) == 0 ? fd : -1;
}


static int peer_closed(int c)
{
    char b;
    struct { long s, us; } tv = { 0, 300000 };
    setsockopt(c, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    return recv(c, &b, 1, 0) == 0;
}

static void settle(unsigned ms) { usleep(ms * 1000); }

static void reset_mgr(void) { *st = 1; *eap = 0; }

static void dump_log(void)
{
    char b[4096]; int fd = open(LOG_PATH, 0), n;
    out("@@LOG-BEGIN\n");
    if (fd >= 0) {
        while ((n = read(fd, b, sizeof b)) > 0) write(1, b, (size_t)n);
        close(fd);
    } else out("(no log)\n");
    out("@@LOG-END\n");
    unlink(LOG_PATH);
}

static void setup_data(void)
{
    u32 *p = mmap64((void *)0x36f000, 0x1000, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_FIXED | MAP_ANON, -1, 0);
    const char *s = "/dev/usb/iAP2";
    int i;
    check(p == (u32 *)0x36f000, "Datenseite 0x36f000");
    *(volatile u32 *)0x36feb0 = 1; *(volatile u32 *)0x36feb4 = 0x11111111;
    *(volatile u32 *)0x36fef8 = 1; *(volatile u32 *)0x36fefc = 0x22222222;
    for (i = 0; s[i]; i++) ((char *)0x36ffd0)[i] = s[i];
}


static void full(void)
{
    int ls = listener(5000), ls2 = listener(5001), c, fd, h;
    check(ls >= 0 && ls2 >= 0, "listen 5000/5001");
    check(*(volatile u32 *)0x18a348 == 0xe51ff004 && *(volatile u32 *)0x1871cc == 0xe51ff004
          && *(volatile u32 *)0x187164 == 0xe51ff004, "R/G/A hooks installed");


    reset_mgr();
    c = client(5000); fd = accept(ls, 0, 0);
    check(fd >= 0 && n_hmi == 1, "1 accept returns after Connected");
    settle(100);
    check(n_r == 1 && *st == 2, "1 R ran, state Connecting");
    check(n_hmi == 1 && hmi_last_state == 3 && hmi_last_method == 3, "1 Connected an HMI");
    check(!peer_closed(c), "1 connection open");
    post(EV_CREATED); settle(300);
    check(n_init == 1 && !bad_path && n_g == 1 && !n_crash && *st == 3, "1 G: init_iap2 with path, Connected");
    post(EV_FINAL); settle(400);
    check(n_a == 1 && n_stop == 1 && *eap == 0, "1 A: stop, EAPService frei");
    check(hmi_last_state == 1 && hmi_last_method == 2 && *st == 1, "1 Disconnected an HMI, Idle");
    close(fd); close(c); settle(200);
    check(n_devdisc == 0, "1 no fallback after A");


    reset_mgr(); hmi_respond = 0; h = n_hmi;
    c = client(5000); fd = accept(ls, 0, 0); settle(300);
    check(fd >= 0 && n_r == 1 && n_devdisc == 1, "2 without R: deviceDisconnected");
    check(n_hmi == h + 2 && hmi_last_state == 1, "2 Connected, dann Disconnected");
    check(peer_closed(c), "2 connection closed with shutdown");
    close(fd); close(c); hmi_respond = 1; settle(200);


    reset_mgr(); h = n_hmi;
    c = client(5001); fd = accept(ls2, 0, 0); settle(200);
    check(fd >= 0 && n_hmi == h && !peer_closed(c), "3 non-wireless without HMI status");
    close(fd); close(c);


    reset_mgr(); h = n_devdisc;
    c = client(5000); fd = accept(ls, 0, 0);
    post(EV_CREATED); settle(300);
    check(n_r == 2 && n_init == 2 && *st == 3, "4 R and G");
    close(fd); close(c); settle(1500);
    check(n_devdisc == h + 1 && n_a == 2 && n_stop == 2 && *eap == 0, "4 fallback: deviceDisconnected, A, stop");
    check(hmi_last_state == 1 && *st == 1, "4 Disconnected, Idle");


    reset_mgr(); h = n_crash;
    post(EV_CREATED); settle(300);
    check(n_crash == h && n_init == 3, "5 guard G without EAPService");
    post(EV_FINAL); settle(200);


    reset_mgr();
    c = client(5000); fd = accept(ls, 0, 0);
    { int c2 = client(5000), fd2 = accept(ls, 0, 0);
      check(fd2 >= 0 && peer_closed(c2) && !peer_closed(c), "6 second wireless connection rejected");
      close(fd2); close(c2); }
    post(EV_CREATED); settle(200); post(EV_FINAL); settle(300);
    close(fd); close(c); settle(200);
    check(bad_obj == 0 && n_cps == 1 && n_cs == 1, "objects and queues correct, one constructor each");
}


static void passive(int hooked)
{
    int ls = listener(5000), c, fd;
    u32 want = hooked ? 0xe51ff004 : 0xe1a0c00d;
    check(*(volatile u32 *)0x18a348 == want && *(volatile u32 *)0x1871cc == want
          && *(volatile u32 *)0x187164 == want, hooked ? "hooks installed" : "hooks not installed");
    reset_mgr();
    c = client(5000); fd = accept(ls, 0, 0); settle(200);
    check(fd >= 0 && n_hmi == 0 && !peer_closed(c), "accept unchanged");
    post(EV_CREATED); settle(200);
    check(n_init == 0 && n_crash == 1, "G without guard (Original)");
    close(fd); close(c);
}

int main(int argc, char **argv)
{
    pthread_t t;
    const char *mode = argc > 1 ? argv[1] : "full";
    char exe[128]; int fd, n = 0;
    if (mode[0] == 'c' && argc > 3) {
        int a = open(argv[2], 0), b = open(argv[3], 0x0301, 0755), r;
        char buf[4096];
        if (a < 0 || b < 0) { out("cp: error\n"); return 1; }
        while ((r = read(a, buf, sizeof buf)) > 0) write(b, buf, (size_t)r);
        close(a); close(b);
        return 0;
    }
    fd = open("/proc/self/exefile", 0);
    if (fd >= 0) { n = read(fd, exe, sizeof exe - 1); close(fd); }
    exe[n > 0 ? n : 0] = 0;
    out("@@INFO exefile="); out(exe); out(" _cmdname="); out(_cmdname(0) ? _cmdname(0) : "(null)"); out(" LD_PRELOAD=");
    out(getenv("LD_PRELOAD") ? getenv("LD_PRELOAD") : "(leer)"); out("\n");
    pthread_mutex_init(&mx, 0); pthread_cond_init(&cv, 0);
    setup_data();
    pthread_create(&t, 0, manager, 0);
    if (mode[0] == 'f') full(); else passive(mode[0] == 'h');
    out(mode); out(": "); outu((unsigned)ok); out(" of "); outu((unsigned)(ok + fail)); out(" passed, HMI-Folge ");
    hmi_seq[hmi_seq_n] = 0; out(hmi_seq); out("\n");
    dump_log();
    return fail != 0;
}
