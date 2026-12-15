/* Test deterministe du tampon : aucune hypothese sur la segmentation TCP.
 * Les deux premieres lignes sont deja dans le lecteur, fd est invalide.
 * Un lecteur qui relit le noyau avant de vider le bloc echoue. */
#include "lignes.h"
int main(void)
{
    lecteur_t r = {0};
    const char *s = "LEN abc\nQUIT\n";
    memcpy(r.block, s, strlen(s));
    r.used = strlen(s);
    char line[CMD_CAP];
    if (next_line(-1, &r, line, sizeof line) != LIGNE_OK ||
        strcmp(line, "LEN abc") || r.pos != 8 || r.used != strlen(s))
        return 1;
    if (next_line(-1, &r, line, sizeof line) != LIGNE_OK ||
        strcmp(line, "QUIT") || r.pos != r.used) return 2;
    return 0;
}
