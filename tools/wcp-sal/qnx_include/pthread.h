/* Minimal QNX 6.5 pthread declarations for the standalone build. */
#ifndef WCP_QNX_PTHREAD_H
#define WCP_QNX_PTHREAD_H
#include <time.h>
typedef int pthread_t;
typedef struct { int __w[4]; } pthread_mutex_t;
typedef struct { int __w[4]; } pthread_cond_t;
int pthread_mutex_init(pthread_mutex_t *, const void *);
int pthread_mutex_lock(pthread_mutex_t *);
int pthread_mutex_unlock(pthread_mutex_t *);
int pthread_cond_init(pthread_cond_t *, const void *);
int pthread_cond_broadcast(pthread_cond_t *);
int pthread_cond_wait(pthread_cond_t *, pthread_mutex_t *);
int pthread_cond_timedwait(pthread_cond_t *, pthread_mutex_t *, const struct timespec *);
int pthread_create(pthread_t *, const void *, void *(*)(void *), void *);
int pthread_detach(pthread_t);
#endif
