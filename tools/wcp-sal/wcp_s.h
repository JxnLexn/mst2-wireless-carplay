/* Portable Phase S interface for the SAL integration prototype. */
#ifndef WCP_S_H
#define WCP_S_H

#define WCP_HMI_DISCONNECTED 1
#define WCP_HMI_CONNECTED    3
#define WCP_HMI_STARTED      4
#define WCP_MGR_IDLE         1

struct wcp_cfg {
    int patch;
    int sal;
    int started;
    unsigned id;
    unsigned wlan_addr;
    char wlan_if[16];
    unsigned port;
    unsigned r_timeout_ms;
    unsigned idle_timeout_ms;
    unsigned tick_ms;
};

struct wcp_ops {
    void (*hmi)(unsigned id, int state, int method);
    void (*dev_disconnected)(void);
    void (*stop_iap2)(void);
    void (*init_iap2)(void *mgr);
    int  (*mgr_state)(void *mgr);
    int  (*eap_null)(void *mgr);
    int  (*usb_present)(void);
    void (*shutdown_fd)(int fd);
    void (*log)(const char *msg);
};


void wcp_cfg_default(struct wcp_cfg *c);
void wcp_cfg_parse(struct wcp_cfg *c, const char *buf, int len);

void wcp_init(const struct wcp_ops *ops, const struct wcp_cfg *cfg);


int  wcp_on_accept(int fd, int is_w);

void wcp_on_close(int fd);

void wcp_hook_R(void *mgr);
void wcp_hook_G(void *mgr);
void wcp_hook_A(void *mgr);


int  wcp_state(void);
int  wcp_w_fd(void);
void wcp_quiesce(void);


int  wcp_fmt(char *out, int cap, const char *fmt, const unsigned *args, int nargs);

#endif
