// A TCP proxy that holds everything the upstream sends for DELAY_US microseconds before passing it on, so every
// query pays one network round trip of DELAY_US, as between an application server and its database in a data center.
//
// By default it sleeps until the next held reply is due on a timerfd (an hrtimer, precise to microseconds on Linux).
// SPIN=1 busy-polls instead while it holds data, for virtual machines whose timers wake up late; it then uses a CPU.
//
//   UPSTREAM_HOST, UPSTREAM_PORT  where to forward to
//   LISTEN_PORT                   default 3306
//   DELAY_US                      default 0
//   SPIN                          default 0
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/timerfd.h>
#include <time.h>
#include <unistd.h>

// A write that would block is retried after this long.
#define RETRY_NS 50000ull

typedef struct chunk { uint64_t due; size_t len, off; struct chunk *next; char data[]; } chunk;
typedef struct buf { chunk *head, *tail; } buf;
typedef struct pair pair;
typedef struct side { int fd; pair *p; int is_up; } side;
struct pair { side c, u; buf to_c, to_u; pair *next_pending; int pending, dead; };

static uint64_t delay_ns;
static pair *pending;
// How late held replies went out, logged every ten seconds: a timer that wakes up late adds to every query.
static uint64_t late_count, late_sum, late_max, late_logged;
static char listener, timer;

static uint64_t now(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return (uint64_t)t.tv_sec * 1000000000ull + t.tv_nsec;
}

static void nonblocking(int fd) {
  int one = 1;
  fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) | O_NONBLOCK);
  setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);
}

static void push(buf *b, const char *d, size_t n, uint64_t due) {
  chunk *c = malloc(sizeof *c + n);
  c->due = due; c->len = n; c->off = 0; c->next = NULL;
  memcpy(c->data, d, n);
  if (b->tail) b->tail->next = c; else b->head = c;
  b->tail = c;
}

static void mark(pair *p) {
  if (!p->pending) { p->pending = 1; p->next_pending = pending; pending = p; }
}

static void free_buf(buf *b) {
  while (b->head) { chunk *n = b->head->next; free(b->head); b->head = n; }
  b->tail = NULL;
}

// Writes what is due. 1 when it all went, 0 when the socket is full, -1 on an error.
static int flush(buf *b, int fd, uint64_t t) {
  while (b->head && b->head->due <= t) {
    chunk *c = b->head;
    ssize_t w = write(fd, c->data + c->off, c->len - c->off);
    if (w < 0) return errno == EAGAIN ? 0 : -1;
    c->off += w;
    if (c->off < c->len) return 0;
    if (c->due) {
      uint64_t late = t - c->due;
      late_count++; late_sum += late;
      if (late > late_max) late_max = late;
    }
    b->head = c->next;
    if (!b->head) b->tail = NULL;
    free(c);
  }
  return 1;
}

static void kill_pair(pair *p) {
  if (p->dead) return;
  p->dead = 1;
  close(p->c.fd); close(p->u.fd);
  free_buf(&p->to_c); free_buf(&p->to_u);
}

// The next moment something held must go out: its due time, or a retry when its socket was full.
static uint64_t next_due(const buf *b, uint64_t t) {
  if (!b->head) return UINT64_MAX;
  return b->head->due > t ? b->head->due : t + RETRY_NS;
}

int main(void) {
  const char *up_host = getenv("UPSTREAM_HOST"), *up_port = getenv("UPSTREAM_PORT");
  const char *delay = getenv("DELAY_US"), *spin_env = getenv("SPIN"), *listen_port = getenv("LISTEN_PORT");
  if (!up_host || !up_port) { fprintf(stderr, "UPSTREAM_HOST and UPSTREAM_PORT are required\n"); return 1; }
  delay_ns = (uint64_t)(delay ? atof(delay) * 1000 : 0);
  int spin = spin_env && atoi(spin_env);
  int port = listen_port ? atoi(listen_port) : 3306;
  prctl(PR_SET_TIMERSLACK, 1UL);

  struct addrinfo hints = {.ai_family = AF_INET, .ai_socktype = SOCK_STREAM}, *up;
  int rc;
  while ((rc = getaddrinfo(up_host, up_port, &hints, &up)) != 0) {
    fprintf(stderr, "resolve %s: %s\n", up_host, gai_strerror(rc));
    sleep(1);
  }
  int ls = socket(AF_INET, SOCK_STREAM, 0), one = 1;
  setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(port), .sin_addr.s_addr = INADDR_ANY};
  if (bind(ls, (void *)&a, sizeof a) || listen(ls, 1024)) { perror("listen"); return 1; }
  fcntl(ls, F_SETFL, O_NONBLOCK);

  int ep = epoll_create1(0), tfd = timerfd_create(CLOCK_MONOTONIC, TFD_NONBLOCK);
  struct epoll_event ev = {.events = EPOLLIN, .data.ptr = &listener};
  epoll_ctl(ep, EPOLL_CTL_ADD, ls, &ev);
  ev.data.ptr = &timer;
  epoll_ctl(ep, EPOLL_CTL_ADD, tfd, &ev);
  fprintf(stderr, "delayproxy :%d -> %s:%s, %llu us, %s\n", port, up_host, up_port,
          (unsigned long long)(delay_ns / 1000), spin ? "spinning" : "timer");

  static char rb[256 * 1024];
  struct epoll_event evs[256];
  uint64_t armed = UINT64_MAX;
  for (;;) {
    int n = epoll_wait(ep, evs, 256, spin && pending ? 0 : -1);
    uint64_t t = now();
    for (int i = 0; i < n; i++) {
      void *tag = evs[i].data.ptr;
      if (tag == &timer) {
        uint64_t expirations;
        while (read(tfd, &expirations, sizeof expirations) > 0) {}
        armed = UINT64_MAX;
        continue;
      }
      if (tag == &listener) {
        int cfd;
        while ((cfd = accept(ls, NULL, NULL)) >= 0) {
          int ufd = socket(AF_INET, SOCK_STREAM, 0);
          if (connect(ufd, up->ai_addr, up->ai_addrlen)) { perror("connect"); close(cfd); close(ufd); continue; }
          pair *p = calloc(1, sizeof *p);
          p->c = (side){cfd, p, 0};
          p->u = (side){ufd, p, 1};
          nonblocking(cfd); nonblocking(ufd);
          struct epoll_event e1 = {.events = EPOLLIN, .data.ptr = &p->c}, e2 = {.events = EPOLLIN, .data.ptr = &p->u};
          epoll_ctl(ep, EPOLL_CTL_ADD, cfd, &e1);
          epoll_ctl(ep, EPOLL_CTL_ADD, ufd, &e2);
        }
        continue;
      }
      side *s = tag;
      pair *p = s->p;
      if (p->dead) continue;
      for (;;) {
        ssize_t r = read(s->fd, rb, sizeof rb);
        if (r > 0) {
          // Replies wait out the whole round trip; requests go straight on.
          if (s->is_up) push(&p->to_c, rb, r, t + delay_ns); else push(&p->to_u, rb, r, 0);
          mark(p);
          continue;
        }
        if (r < 0 && errno == EAGAIN) break;
        kill_pair(p); mark(p);
        break;
      }
    }

    // Write out what is due. A pair with nothing left drops off the list; a dead one is freed here, after this
    // round's events, which were the last that could name it.
    uint64_t due = UINT64_MAX;
    t = now();
    pair **pp = &pending;
    while (*pp) {
      pair *p = *pp;
      if (!p->dead) {
        int a1 = flush(&p->to_u, p->u.fd, t), a2 = a1 < 0 ? -1 : flush(&p->to_c, p->c.fd, t);
        if (a1 < 0 || a2 < 0) kill_pair(p);
      }
      if (p->dead || (!p->to_u.head && !p->to_c.head)) {
        *pp = p->next_pending;
        p->pending = 0;
        if (p->dead) free(p);
        continue;
      }
      uint64_t d1 = next_due(&p->to_u, t), d2 = next_due(&p->to_c, t);
      if (d1 < due) due = d1;
      if (d2 < due) due = d2;
      pp = &p->next_pending;
    }
    if (late_count && t - late_logged > 10000000000ull) {
      fprintf(stderr, "%llu replies held, late by %llu us on average, %llu us at most\n",
              (unsigned long long)late_count, (unsigned long long)(late_sum / late_count / 1000),
              (unsigned long long)(late_max / 1000));
      late_count = late_sum = late_max = 0;
      late_logged = t;
    }
    if (!spin && due != armed) {
      struct itimerspec at = {0};
      if (due != UINT64_MAX) { at.it_value.tv_sec = due / 1000000000ull; at.it_value.tv_nsec = due % 1000000000ull; }
      timerfd_settime(tfd, TFD_TIMER_ABSTIME, &at, NULL);
      armed = due;
    }
  }
}
