#include "lignes.h"

/* TODO Q3 : remplacer cette lecture octet par octet par une lecture
 * en blocs. Utiliser r->pos et r->used ; conserver le suffixe apres LF.
 * Cette version est un point de depart issu du TP1. */
static int read_octet(int fd, lecteur_t *r, unsigned char *c)
{
    (void)r;
    ssize_t n;
    do { n = recv(fd, c, 1, 0); } while (n < 0 && errno == EINTR);
    return (int)n;
}

/* Fourni : accumule une ligne, retire LF et rejette les octets non ASCII.
 * Une ligne invalide ou trop longue est consommee JUSQU'A son LF pour
 * retrouver la frontiere de la ligne suivante, sans deborder du tampon.
 * Le compteur ne peut pas depasser cap-1. EOF avant LF => ligne partielle. */
int next_line(int fd, lecteur_t *r, char *line, size_t cap)
{
    if (cap == 0) { errno = EINVAL; return LIGNE_SYS; }
    size_t n = 0;
    int invalide = 0, longue = 0;
    for (;;) {
        unsigned char c;
        int rc = read_octet(fd, r, &c);
        if (rc < 0) return LIGNE_SYS;
        if (rc == 0) return n || longue ? LIGNE_PARTIELLE : LIGNE_EOF;
        if (c == '\n') {
            line[n] = '\0';
            if (longue) return LIGNE_LONGUE;
            if (invalide) return LIGNE_INVALIDE;
            return LIGNE_OK;
        }
        if (c < 32 || c > 126) invalide = 1;
        if (n == cap - 1) longue = 1;
        else line[n++] = (char)c;
    }
}
