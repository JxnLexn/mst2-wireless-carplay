/* Host simulation tests for the Phase S session state machine. */
#include "wcp_s.h"
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static int pass, fail;
#define CHECK(c, msg) do { if (c) pass++; else { fail++; printf("FAIL %s:%d %s\n", __FILE__, __LINE__, msg); } } while (0)

struct mgr { volatile int state; void *volatile eap; volatile int finalized_pending; };
static struct mgr M;
static int eap_obj;
static volatile int n_conn, n_started, n_disc, n_devdisc, n_stop, n_init, n_shut, n_crash, usb;
static volatile int last_id, last_method_disc, last_method_conn, shut_fd;
static volatile int sim_teardown_ms = 300;
static volatile int verbose;

static void op_hmi(unsigned id, int st, int method)
{
    last_id = (int)id;
    if (st == WCP_HMI_CONNECTED) { n_conn++; last_method_conn = method; }
    else if (st == WCP_HMI_STARTED) n_started++;
    else if (st == WCP_HMI_DISCONNECTED) { n_disc++; last_method_disc = method; }
}

static void *forced_teardown(void *a)
{
    (void)a;
    usleep((useconds_t)sim_teardown_ms * 1000);
    if (M.state == 3 && !M.finalized_pending) M.state = 1;
    return 0;
}

static void op_devdisc(void)
{
    n_devdisc++;
    if (M.state == 2) M.state = 1;
    else if (M.state == 3) {
        pthread_t t;
        pthread_create(&t, 0, forced_teardown, 0);
        pthread_detach(t);
    }
}
static void op_stop(void) { n_stop++; M.eap = 0; }
static void op_init(void *m) { n_init++; ((struct mgr *)m)->eap = &eap_obj; }
static int op_state(void *m) { return ((struct mgr *)m)->state; }
static int op_eap0(void *m) { return ((struct mgr *)m)->eap == 0; }
static int op_usb(void) { return usb; }
static void op_shut(int fd) { n_shut++; shut_fd = fd; }
static void op_log(const char *m) { if (verbose) printf("  log: %s\n", m); }

static const struct wcp_ops ops = {
    op_hmi, op_devdisc, op_stop, op_init, op_state, op_eap0, op_usb, op_shut, op_log
};


static void sal_R(void) { wcp_hook_R(&M); M.state = 2; }
static void sal_G(void)
{
    wcp_hook_G(&M);
    if (M.eap == 0) n_crash++;
    else M.state = 3;
}
static void sal_finalized(void) { M.finalized_pending = 1; wcp_hook_A(&M); M.state = 1; M.finalized_pending = 0; }

static void reset(void)
{
    n_conn = n_started = n_disc = n_devdisc = n_stop = n_init = n_shut = n_crash = 0;
    usb = 0; shut_fd = -1;
    M.state = 1; M.eap = 0; M.finalized_pending = 0;
}

static void msleep(int ms) { usleep((useconds_t)ms * 1000); }


struct acc { int fd, w, rc; pthread_t t; };
static void *acc_thread(void *a) { struct acc *x = a; x->rc = wcp_on_accept(x->fd, x->w); return 0; }
static void acc_start(struct acc *x, int fd, int w) { x->fd = fd; x->w = w; x->rc = -1; pthread_create(&x->t, 0, acc_thread, x); }
static int acc_join(struct acc *x) { pthread_join(x->t, 0); return x->rc; }

static void wait_conn(int n) { int i; for (i = 0; i < 200 && n_conn < n; i++) msleep(5); }


static int start_session(int fd)
{
    struct acc a;
    acc_start(&a, fd, 1);
    wait_conn(n_conn + 1);
    msleep(20);
    sal_R();
    return acc_join(&a);
}

static void t_cfg(void)
{
    struct wcp_cfg c;
    const char *txt = "# Kommentar\npatch\n sal \nstarted\nid=0x1234abcd\nwlan_addr=10.1.2.3\nwlan_if=uap0\nport=7000\nr_timeout_ms=50\nunbekannt\nidle_timeout_ms=abc\n";
    wcp_cfg_default(&c);
    CHECK(c.port == 5000 && c.wlan_addr == 0xc0a80201u && !strcmp(c.wlan_if, "wlan0"), "defaults");
    CHECK(!c.patch && !c.sal && !c.started && c.r_timeout_ms == 2000 && c.idle_timeout_ms == 30000, "defaults disabled");
    wcp_cfg_parse(&c, txt, (int)strlen(txt));
    CHECK(c.patch && c.sal && c.started, "switches");
    CHECK(c.id == 0x1234abcdu, "id");
    CHECK(c.wlan_addr == 0x0a010203u && !strcmp(c.wlan_if, "uap0") && c.port == 7000, "Adresse, Schnittstelle, Port");
    CHECK(c.r_timeout_ms == 2000, "r_timeout_ms unter Minimum ignoriert");
    CHECK(c.idle_timeout_ms == 30000, "ungueltige Zahl ignoriert");
    {
        char b[64]; unsigned a[3] = { 42, 0xbeef, (unsigned)-5 };
        wcp_fmt(b, sizeof b, "a=%u b=%x c=%d %%", a, 3);
        CHECK(!strcmp(b, "a=42 b=0xbeef c=-5 %"), "wcp_fmt");
        wcp_fmt(b, 6, "abcdefgh", a, 0);
        CHECK(!strcmp(b, "abcde"), "wcp_fmt kappt");
    }
}

int main(int argc, char **argv)
{
    struct wcp_cfg c;
    struct acc a, b;
    int rc;
    verbose = argc > 1 && !strcmp(argv[1], "-v");

    t_cfg();

    wcp_cfg_default(&c);
    c.patch = 1; c.sal = 1; c.id = 0x5a5a; c.r_timeout_ms = 200; c.idle_timeout_ms = 800; c.tick_ms = 20;
    wcp_init(&ops, &c);


    reset();
    rc = start_session(10);
    CHECK(rc == 1 && n_conn == 1 && last_method_conn == 3 && last_id == 0x5a5a, "1: wireless accepted after R, Connected with method 3 and id");
    CHECK(wcp_w_fd() == 10 && wcp_state() == 2, "1: aktiv");
    sal_G();
    CHECK(n_init == 1 && n_crash == 0 && M.state == 3, "1: G legt EAPService an, no Absturz");
    CHECK(n_started == 0, "1: without switches no Started");
    sal_finalized();
    CHECK(n_stop == 1 && n_disc == 1 && last_method_disc == 2 && n_devdisc == 0, "1: A sends Stop and Disconnected (method 2)");
    wcp_on_close(10);
    wcp_quiesce();
    CHECK(wcp_state() == 0 && n_devdisc == 0 && n_disc == 1 && n_stop == 1, "1: close after A without fallback");
    CHECK(M.eap == 0, "1: EAPService geloescht");


    reset();
    acc_start(&a, 11, 1);
    rc = acc_join(&a);
    CHECK(rc == 0 && n_conn == 1 && n_devdisc == 1 && n_disc == 1 && n_shut == 1 && shut_fd == 11, "2: abort with deviceDisconnected, Disconnected and shutdown");
    CHECK(wcp_state() == 0 && wcp_w_fd() == -1, "2: wieder Idle");
    wcp_on_close(11);
    wcp_quiesce();
    CHECK(n_devdisc == 1 && n_disc == 1, "2: close daafter without Wirkung");


    reset();
    rc = start_session(12);
    CHECK(rc == 1 && M.state == 2, "3: Connecting");
    wcp_on_close(12);
    wcp_quiesce();
    CHECK(n_devdisc == 1 && M.state == 1, "3: deviceDisconnected sets manager to Idle");
    CHECK(n_stop == 0 && n_disc == 1 && wcp_state() == 0, "3: no Stop (no G), Disconnected, Idle");


    reset();
    sim_teardown_ms = 600;
    start_session(13);
    sal_G();
    wcp_on_close(13);
    msleep(60);
    CHECK(n_devdisc == 1 && n_disc == 0, "4: deviceDisconnected, wait for finalized");
    sal_finalized();
    wcp_quiesce();
    CHECK(n_stop == 1 && n_disc == 1 && wcp_state() == 0, "4: A finished, no doppeltes Disconnected");
    msleep(700);
    CHECK(n_stop == 1 && n_disc == 1, "4: nots queued afterward");


    reset();
    sim_teardown_ms = 150;
    start_session(14);
    sal_G();
    wcp_on_close(14);
    wcp_quiesce();
    CHECK(n_devdisc == 1 && M.state == 1, "5: Zwangsabbau to Idle");
    CHECK(n_stop == 1 && n_disc == 1 && M.eap == 0 && wcp_state() == 0, "5: fallback sends Stop and Disconnected");


    reset();
    sim_teardown_ms = 100000;
    start_session(15);
    sal_G();
    wcp_on_close(15);
    msleep(300);
    CHECK(n_disc == 0, "6: still waiting");
    wcp_quiesce();
    CHECK(n_stop == 1 && n_disc == 1 && wcp_state() == 0, "6: stop and disconnect after timeout");
    M.state = 1;
    sim_teardown_ms = 300;


    reset();
    usb = 1;
    acc_start(&a, 16, 1);
    CHECK(acc_join(&a) == 0 && n_conn == 0 && n_shut == 1 && shut_fd == 16, "7: rejected without Connected");


    reset();
    M.eap = &eap_obj;
    sal_R();
    usb = 1; sal_G(); usb = 0;
    CHECK(n_init == 0 && n_crash == 0 && n_started == 0, "8: G leaves USB unchanged");
    acc_start(&a, 17, 1);
    CHECK(acc_join(&a) == 0 && n_conn == 0, "8: wireless rejected while manager active");
    sal_finalized();
    CHECK(n_stop == 0 && n_disc == 0, "8: A leaves USB unchanged");


    reset();
    start_session(18);
    sal_G();
    usb = 1;
    msleep(80);
    CHECK(n_shut == 1 && shut_fd == 18, "9: W per shutdown finished");
    wcp_on_close(18);
    sal_finalized();
    wcp_quiesce();
    CHECK(n_stop == 1 && n_disc == 1 && wcp_state() == 0, "9: cleanly ended");
    msleep(80);
    CHECK(n_shut == 1, "9: only one shutdown");


    reset();
    acc_start(&a, 19, 1);
    wait_conn(1);
    acc_start(&b, 20, 1);
    CHECK(acc_join(&b) == 0 && shut_fd == 20, "10: second wireless connection rejected while waiting for R");
    sal_R();
    CHECK(acc_join(&a) == 1, "10: erste wireless accepted");
    acc_start(&b, 21, 1);
    CHECK(acc_join(&b) == 0 && n_conn == 1, "10: another wireless connection rejected during session");
    sal_G(); sal_finalized(); wcp_on_close(19); wcp_quiesce();
    CHECK(wcp_state() == 0 && n_disc == 1, "10: erste session cleanly ended");


    reset();
    acc_start(&a, 22, 0);
    CHECK(acc_join(&a) == 1 && n_conn == 0 && n_shut == 0, "11: non-wireless passes through");
    wcp_on_close(22);
    wcp_quiesce();
    CHECK(n_devdisc == 0 && n_disc == 0, "11: close without Wirkung");


    reset();
    sal_R();
    sal_G();
    CHECK(n_init == 1 && n_crash == 0 && n_started == 0, "12: null guard outside wireless too");
    sal_finalized();
    CHECK(n_stop == 0 && n_disc == 0, "12: A without W without modification");


    reset();
    start_session(23);
    M.eap = &eap_obj;
    sal_G();
    CHECK(n_init == 0 && n_crash == 0, "13: no zweites requestInitIAP2Connection");
    sal_finalized(); wcp_on_close(23); wcp_quiesce();


    wcp_cfg_default(&c);
    c.sal = 1; c.started = 1; c.r_timeout_ms = 200; c.idle_timeout_ms = 800; c.tick_ms = 20;
    wcp_init(&ops, &c);
    reset();
    start_session(24);
    sal_G();
    CHECK(n_started == 1, "14: Started after G");
    sal_finalized(); wcp_on_close(24); wcp_quiesce();
    CHECK(n_disc == 1 && n_stop == 1, "14: Ende normal");


    wcp_cfg_default(&c);
    c.patch = 1; c.r_timeout_ms = 200;
    wcp_init(&ops, &c);
    reset();
    acc_start(&a, 25, 1);
    CHECK(acc_join(&a) == 1 && n_conn == 0, "15: W passed through");
    sal_R(); sal_G();
    CHECK(n_init == 0 && n_crash == 1, "15: without sal there is no guard, logging only");
    sal_finalized(); wcp_on_close(25);
    CHECK(n_stop == 0 && n_disc == 0 && n_devdisc == 0, "15: no messages");

    printf("T1: %d of %d passed\n", pass, pass + fail);
    return fail ? 1 : 0;
}
