/* Runtime patch test target, linked as ET_EXEC at 0x100000.
 * target(7) returns 8 before the patch and 1008 after it. */
typedef unsigned int size_t;
extern int write(int, const void *, size_t);
extern unsigned int sleep(unsigned int);

__attribute__((noinline, used)) int target(int x)
{
    volatile int y = x;
    return y + 1;
}

static void out(const char *s)
{
    size_t n = 0;
    while (s[n]) n++;
    write(1, s, n);
}

static void report(const char *who, int r)
{
    out(who);
    if (r == 1008) out(": PATCHED target=1008\n");
    else if (r == 8) out(": BASE target=8\n");
    else out(": FAIL unexpected result\n");
}

int main(int argc, char **argv)
{
    int (*volatile f)(int) = target;
    const char *who = argc > 1 ? argv[1] : "run";
    report(who, f(7));
    if (argc > 2) {          /* second call after a delay for the parallel test */
        sleep(3);
        report(who, f(7));
    }
    return 0;
}
