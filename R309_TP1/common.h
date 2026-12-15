#ifndef COMMON_H
#define COMMON_H
#include <errno.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>

/* Lecture stricte d'un entier decimal non signe, dans les limites donnees. */
static inline int number(const char *s, unsigned long min, unsigned long max,
                         unsigned long *out)
{
    if (*s == '\0') return -1;
    for (const char *p = s; *p; ++p)
        if (*p < '0' || *p > '9') return -1;
    errno = 0;
    char *end;
    unsigned long n = strtoul(s, &end, 10);
    if (errno || *end || n < min || n > max) return -1;
    *out = n;
    return 0;
}

/* TCP : un envoi peut etre partiel. Avancer uniquement des octets acceptes.
 * MSG_NOSIGNAL est une option Linux ; l'erreur EPIPE reste detectable. */
static inline int send_all(int fd, const char *buf, size_t len)
{
    size_t off = 0;
    while (off < len) {
        ssize_t n = send(fd, buf + off, len - off, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return -1;
        off += (size_t)n;
    }
    return 0;
}

/* Lecture volontairement simple, un octet a la fois : aucun octet suivant
 * LF ne sera consomme. Ce n'est pas une strategie performante en production.
 * 1 = ligne complete ; 0 = EOF avant tout octet ; -1 = erreur systeme ;
 * -2 = ligne incomplete, invalide ou trop longue. LF est retire. */
static inline int read_line(int fd, char *line, size_t cap)
{
    size_t i = 0;
    while (1) {
        unsigned char c;
        ssize_t n = recv(fd, &c, 1, 0);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (n == 0) return i == 0 ? 0 : -2;
        if (c == '\n') { line[i] = '\0'; return 1; }
        if (c < 32 || c > 126 || i + 1 >= cap) return -2;
        line[i++] = (char)c;
    }
}
#endif
