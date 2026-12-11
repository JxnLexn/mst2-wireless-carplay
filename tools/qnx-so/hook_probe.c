/* Generic QNX 6.5 LD_PRELOAD test library built with clang and lld.
 * It wraps target_b() and calls the next definition through RTLD_NEXT. */
typedef unsigned int size_t;
typedef int ssize_t;

void *dlsym(void *handle, const char *name);
ssize_t write(int fd, const void *buf, size_t n);
#define RTLD_NEXT ((void *)-3)

static void say(const char *s)
{
    size_t n = 0;
    while (s[n])
        n++;
    write(1, s, n);
}

__attribute__((constructor)) static void hook_init(void)
{
    say("hook: loaded\n");
}

int target_b(int x)
{
    static int (*next)(int);
    if (!next)
        next = (int (*)(int))dlsym(RTLD_NEXT, "target_b");
    say(next ? "hook: target_b, original found\n" : "hook: target_b, no original\n");
    return next ? next(x) + 1000 : -1;
}
