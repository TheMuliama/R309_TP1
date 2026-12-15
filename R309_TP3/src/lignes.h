#ifndef LIGNES_H
#define LIGNES_H
#include "common.h"

#define CMD_CAP 256  /* 255 octets de texte + NUL */
#define RESP_CAP 512 /* suffisant meme pour un double fini en format fixe */
#define BLOC 256

typedef struct {
    unsigned char block[BLOC];
    size_t pos, used;
} lecteur_t;

enum {
    LIGNE_OK = 1, LIGNE_EOF = 0, LIGNE_SYS = -1,
    LIGNE_PARTIELLE = -2, LIGNE_INVALIDE = -3, LIGNE_LONGUE = -4
};

/* Etat initialise a {0}, un lecteur par connexion. Les octets non
 * consommes sont block[pos..used-1]. Ne jamais le recreer a chaque ligne. */
int next_line(int fd, lecteur_t *r, char *line, size_t cap);
#endif
