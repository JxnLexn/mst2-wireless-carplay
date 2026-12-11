/* Portable Phase S session state machine and fallback worker. */
#include "wcp_s.h"
#include <pthread.h>
#include <time.h>

enum { S_IDLE = 0, S_WAIT_R = 1, S_ACTIVE = 2, S_ENDING = 3 };

static const struct wcp_ops *O;
static struct wcp_cfg C;
static pthread_mutex_t mu;
static pthread_cond_t cv;

static struct {
    int state;
    volatile int w_fd;
    int r_seen, g_done, a_done;
    int fallback;
    int usb_kill;
    int worker, busy;
    void *mgr;
} s;



int wcp_fmt(char *out, int cap, const char *fmt, const unsigned *args, int nargs)
{
    int n = 0, a = 0;
    if (cap <= 0) return 0;
    while (*fmt && n < cap - 1) {
        char c = *fmt++;
        if (c != '%' || !*fmt) { out[n++] = c; continue; }
        c = *fmt++;
        if (c == '%') { out[n++] = '%'; continue; }
        {
            unsigned v = a < nargs ? args[a] : 0, base = (c == 'x') ? 16 : 10;
            char t[12]; int k = 0;
            a++;
            if (c == 'd' && (int)v < 0) { out[n++] = '-'; v = (unsigned)(-(int)v); }
            if (c == 'x') { if (n < cap - 1) out[n++] = '0'; if (n < cap - 1) out[n++] = 'x'; }
            do { t[k++] = "0123456789abcdef"[v % base]; v /= base; } while (v && k < 11);
            while (k && n < cap - 1) out[n++] = t[--k];
        }
    }
    out[n] = 0;
    return n;
}

static void logf_(const char *fmt, unsigned a0, unsigned a1, unsigned a2)
{
    char b[160];
    unsigned args[3];
    args[0] = a0; args[1] = a1; args[2] = a2;
    wcp_fmt(b, sizeof b, fmt, args, 3);
    if (O && O->log) O->log(b);
}

static int streq_n(const char *a, int alen, const char *b)
{
    int i = 0;
    for (; i < alen; i++) if (!b[i] || a[i] != b[i]) return 0;
    return b[i] == 0;
}

static unsigned num(const char *p, int len, int *ok)
{
    unsigned v = 0, base = 10;
    int i = 0;
    *ok = len > 0;
    if (len > 2 && p[0] == '0' && (p[1] == 'x' || p[1] == 'X')) { base = 16; i = 2; }
    for (; i < len; i++) {
        char c = p[i];
        unsigned d;
        if (c >= '0' && c <= '9') d = (unsigned)(c - '0');
        else if (base == 16 && c >= 'a' && c <= 'f') d = (unsigned)(c - 'a' + 10);
        else if (base == 16 && c >= 'A' && c <= 'F') d = (unsigned)(c - 'A' + 10);
        else { *ok = 0; return 0; }
        v = v * base + d;
    }
    return v;
}

static unsigned ipv4(const char *p, int len, int *ok)
{
    unsigned v = 0, part = 0;
    int dots = 0, digits = 0, i;
    for (i = 0; i < len; i++) {
        if (p[i] == '.') {
            if (!digits || part > 255) { *ok = 0; return 0; }
            v = (v << 8) | part; part = 0; digits = 0; dots++;
        } else if (p[i] >= '0' && p[i] <= '9') {
            part = part * 10 + (unsigned)(p[i] - '0'); digits++;
        } else { *ok = 0; return 0; }
    }
    *ok = dots == 3 && digits && part <= 255;
    return (v << 8) | part;
}

void wcp_cfg_default(struct wcp_cfg *c)
{
    int i;
    char *z = (char *)c;
    for (i = 0; i < (int)sizeof *c; i++) z[i] = 0;
    c->wlan_addr = (192u << 24) | (168u << 16) | (2u << 8) | 1u;
    c->wlan_if[0] = 'w'; c->wlan_if[1] = 'l'; c->wlan_if[2] = 'a';
    c->wlan_if[3] = 'n'; c->wlan_if[4] = '0';
    c->port = 5000;
    c->r_timeout_ms = 2000;
    c->idle_timeout_ms = 30000;
    c->tick_ms = 500;
}

void wcp_cfg_parse(struct wcp_cfg *c, const char *buf, int len)
{
    int i = 0;
    while (i < len) {
        int st = i, en, eq = -1, ok = 0;
        while (i < len && buf[i] != '\n') i++;
        en = i++;
        while (st < en && (buf[st] == ' ' || buf[st] == '\t')) st++;
        while (en > st && (buf[en - 1] == ' ' || buf[en - 1] == '\t' || buf[en - 1] == '\r')) en--;
        if (st >= en || buf[st] == '#') continue;
        { int k; for (k = st; k < en; k++) if (buf[k] == '=') { eq = k; break; } }
        if (eq < 0) {
            if (streq_n(buf + st, en - st, "patch")) c->patch = 1;
            else if (streq_n(buf + st, en - st, "sal")) c->sal = 1;
            else if (streq_n(buf + st, en - st, "started")) c->started = 1;
            continue;
        }
        {
            const char *k = buf + st, *v = buf + eq + 1;
            int kl = eq - st, vl = en - eq - 1;
            unsigned x;
            if (streq_n(k, kl, "wlan_addr")) { x = ipv4(v, vl, &ok); if (ok) c->wlan_addr = x; }
            else if (streq_n(k, kl, "wlan_if")) {
                if (vl > 0 && vl < (int)sizeof c->wlan_if) {
                    int j; for (j = 0; j < vl; j++) c->wlan_if[j] = v[j];
                    c->wlan_if[vl] = 0;
                }
            } else {
                x = num(v, vl, &ok);
                if (!ok) continue;
                if (streq_n(k, kl, "id")) c->id = x;
                else if (streq_n(k, kl, "port") && x && x < 65536) c->port = x;
                else if (streq_n(k, kl, "r_timeout_ms") && x >= 100 && x <= 10000) c->r_timeout_ms = x;
                else if (streq_n(k, kl, "idle_timeout_ms") && x >= 1000 && x <= 120000) c->idle_timeout_ms = x;
                else if (streq_n(k, kl, "tick_ms") && x >= 10 && x <= 5000) c->tick_ms = x;
            }
        }
    }
}



static void deadline(struct timespec *t, unsigned ms)
{
    clock_gettime(CLOCK_REALTIME, t);
    t->tv_sec += ms / 1000;
    t->tv_nsec += (long)(ms % 1000) * 1000000L;
    if (t->tv_nsec >= 1000000000L) { t->tv_sec++; t->tv_nsec -= 1000000000L; }
}

static int passed(const struct timespec *t)
{
    struct timespec n;
    clock_gettime(CLOCK_REALTIME, &n);
    return n.tv_sec > t->tv_sec || (n.tv_sec == t->tv_sec && n.tv_nsec >= t->tv_nsec);
}

static void wait_ms(unsigned ms)
{
    struct timespec t;
    deadline(&t, ms);
    pthread_cond_timedwait(&cv, &mu, &t);
}

static void hmi(int state)
{
    O->hmi(C.id, state, state == WCP_HMI_DISCONNECTED ? 2 : 3);
}



static void *worker(void *arg)
{
    (void)arg;
    pthread_mutex_lock(&mu);
    for (;;) {
        if (s.fallback && s.state == S_ENDING) {
            struct timespec t;
            s.fallback = 0;
            s.busy = 1;
            pthread_mutex_unlock(&mu);
            logf_("wcp: W finished without A, deviceDisconnected", 0, 0, 0);
            O->dev_disconnected();
            pthread_mutex_lock(&mu);
            deadline(&t, C.idle_timeout_ms);
            while (!s.a_done && !(s.mgr && O->mgr_state(s.mgr) == WCP_MGR_IDLE) && !passed(&t))
                wait_ms(C.tick_ms < 100 ? C.tick_ms : 100);
            if (!s.a_done) {
                int g = s.g_done, idle = s.mgr && O->mgr_state(s.mgr) == WCP_MGR_IDLE;
                s.a_done = 1;
                s.state = S_IDLE;
                pthread_mutex_unlock(&mu);
                logf_("wcp: fallback without A, idle=%u g=%u", (unsigned)idle, (unsigned)g, 0);
                if (g) O->stop_iap2();
                hmi(WCP_HMI_DISCONNECTED);
                pthread_mutex_lock(&mu);
            } else {
                s.state = S_IDLE;
                logf_("wcp: A im fallback gekommen", 0, 0, 0);
            }
            continue;
        }
        if (s.state == S_ACTIVE && s.w_fd >= 0 && !s.usb_kill && O->usb_present()) {
            logf_("wcp: USB-iPhone erschienen, W beenden", 0, 0, 0);
            s.usb_kill = 1;
            O->shutdown_fd(s.w_fd);
        }
        s.busy = 0;
        pthread_cond_broadcast(&cv);
        wait_ms(C.tick_ms);
    }
    return 0;
}

static void ensure_worker(void)
{
    pthread_t t;
    if (s.worker) return;
    if (pthread_create(&t, 0, worker, 0) == 0) {
        pthread_detach(t);
        s.worker = 1;
    } else {
        logf_("wcp: worker did not start", 0, 0, 0);
    }
}



void wcp_init(const struct wcp_ops *ops, const struct wcp_cfg *cfg)
{
    static int once;
    if (!once) {
        pthread_mutex_init(&mu, 0);
        pthread_cond_init(&cv, 0);
        once = 1;
    }
    pthread_mutex_lock(&mu);
    O = ops;
    C = *cfg;
    s.state = S_IDLE;
    s.w_fd = -1;
    s.mgr = 0;
    pthread_mutex_unlock(&mu);
    logf_("wcp: init patch=%u sal=%u started=%u", (unsigned)C.patch, (unsigned)C.sal, (unsigned)C.started);
}

int wcp_on_accept(int fd, int is_w)
{
    struct timespec t;
    const char *why = 0;
    if (!O || !C.sal || !is_w) return 1;
    pthread_mutex_lock(&mu);
    ensure_worker();
    if (!s.worker) why = "wcp: wireless rejected, no worker";
    else if (s.state != S_IDLE) why = "wcp: wireless rejected, session active";
    else if (O->usb_present()) why = "wcp: wireless rejected, USB iPhone present";
    else if (s.mgr && O->mgr_state(s.mgr) != WCP_MGR_IDLE) why = "wcp: wireless rejected, manager not idle";
    if (why) {
        pthread_mutex_unlock(&mu);
        if (O->log) O->log(why);
        O->shutdown_fd(fd);
        return 0;
    }
    s.state = S_WAIT_R;
    s.w_fd = fd;
    s.r_seen = s.g_done = s.a_done = s.usb_kill = s.fallback = 0;
    pthread_mutex_unlock(&mu);

    logf_("wcp: wireless accepted, Connected", 0, 0, 0);
    hmi(WCP_HMI_CONNECTED);

    pthread_mutex_lock(&mu);
    deadline(&t, C.r_timeout_ms);
    while (!s.r_seen && !passed(&t))
        pthread_cond_timedwait(&cv, &mu, &t);
    if (!s.r_seen) {
        s.state = S_IDLE;
        s.w_fd = -1;
        pthread_mutex_unlock(&mu);
        logf_("wcp: no R within %u ms, abort", C.r_timeout_ms, 0, 0);
        O->dev_disconnected();
        hmi(WCP_HMI_DISCONNECTED);
        O->shutdown_fd(fd);
        return 0;
    }
    s.state = S_ACTIVE;
    pthread_mutex_unlock(&mu);
    logf_("wcp: R erhalten, W freigegeben", 0, 0, 0);
    return 1;
}

void wcp_on_close(int fd)
{
    if (!O || fd < 0 || s.w_fd != fd) return;
    pthread_mutex_lock(&mu);
    if (fd == s.w_fd) {
        s.w_fd = -1;
        if (s.a_done) {
            s.state = S_IDLE;
        } else if (s.state == S_ACTIVE) {
            s.state = S_ENDING;
            s.fallback = 1;
            s.busy = 1;
            pthread_cond_broadcast(&cv);
        }
    }
    pthread_mutex_unlock(&mu);
}

void wcp_hook_R(void *mgr)
{
    int w;
    if (!O) return;
    pthread_mutex_lock(&mu);
    s.mgr = mgr;
    w = s.state == S_WAIT_R;
    if (w) { s.r_seen = 1; pthread_cond_broadcast(&cv); }
    pthread_mutex_unlock(&mu);
    logf_("wcp: R w=%u", (unsigned)w, 0, 0);
}

void wcp_hook_G(void *mgr)
{
    int mine, eap0, usb;
    if (!O) return;
    pthread_mutex_lock(&mu);
    s.mgr = mgr;
    mine = s.state == S_ACTIVE || s.state == S_ENDING;
    pthread_mutex_unlock(&mu);
    eap0 = O->eap_null(mgr);
    usb = O->usb_present();
    logf_("wcp: G w=%u eap0=%u usb=%u", (unsigned)mine, (unsigned)eap0, (unsigned)usb);
    if (!C.sal) return;

    if (eap0 && (mine || !usb)) {
        logf_("wcp: G ruft requestInitIAP2Connection", 0, 0, 0);
        O->init_iap2(mgr);
    }
    if (mine) {
        pthread_mutex_lock(&mu);
        s.g_done = 1;
        pthread_mutex_unlock(&mu);
        if (C.started) hmi(WCP_HMI_STARTED);
    }
}

void wcp_hook_A(void *mgr)
{
    int mine, g = 0;
    if (!O) return;
    pthread_mutex_lock(&mu);
    s.mgr = mgr;
    mine = (s.state == S_ACTIVE || s.state == S_ENDING) && !s.a_done;
    if (mine) {
        s.a_done = 1;
        g = s.g_done;
        if (s.w_fd < 0) s.state = S_IDLE;
        pthread_cond_broadcast(&cv);
    }
    pthread_mutex_unlock(&mu);
    logf_("wcp: A w=%u g=%u", (unsigned)mine, (unsigned)g, 0);
    if (!mine) return;
    if (g) O->stop_iap2();
    hmi(WCP_HMI_DISCONNECTED);
}

int wcp_state(void) { return s.state; }
int wcp_w_fd(void) { return s.w_fd; }

void wcp_quiesce(void)
{
    struct timespec t;
    pthread_mutex_lock(&mu);
    deadline(&t, 5000);
    while ((s.busy || s.fallback || s.state == S_ENDING) && !passed(&t))
        pthread_cond_timedwait(&cv, &mu, &t);
    pthread_mutex_unlock(&mu);
}
