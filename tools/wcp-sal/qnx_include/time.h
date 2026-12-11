/* Minimal QNX 6.5 time declarations for the standalone build. */
#ifndef WCP_QNX_TIME_H
#define WCP_QNX_TIME_H
struct timespec { long tv_sec; long tv_nsec; };
#define CLOCK_REALTIME 0
int clock_gettime(int, struct timespec *);
#endif
