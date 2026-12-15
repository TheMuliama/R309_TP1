#ifndef FICHIERS_H
#define FICHIERS_H

#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define TAILLE_MAX 1048576UL /* 1 Mio, comme dans le client du TP1. */

typedef enum {
    FICHIER_OK, FICHIER_INVALIDE, FICHIER_INCONNU,
    FICHIER_ABSENT, FICHIER_TROP_GRAND, FICHIER_ERREUR
} statut_fichier;

/* Ce module est fourni. Le repertoire mois/ est un repertoire de TP
 * controle par l'utilisateur qui lance le serveur. On ne transmet jamais
 * un chemin arbitraire recu du reseau a open().
 * Succes : *fd est ouvert en lecture et *taille contient le nombre d'octets.
 * L'appelant devra fermer *fd. Echec : aucun descripteur ouvert ne subsiste.
 * Les fichiers doivent rester stables pendant la transmission. */
static inline statut_fichier ouvrir_mois(const char *nom, int *fd, size_t *taille)
{
    static const char *const mois[] = {
        "janvier", "fevrier", "mars", "avril", "mai", "juin",
        "juillet", "aout", "septembre", "octobre", "novembre", "decembre"
    };
    *fd = -1;
    *taille = 0;
    size_t n = strlen(nom);
    if (n == 0 || n > 32) return FICHIER_INVALIDE;
    for (size_t i = 0; i < n; ++i)
        if (nom[i] < 'a' || nom[i] > 'z') return FICHIER_INVALIDE;
    size_t i;
    for (i = 0; i < sizeof mois / sizeof mois[0]; ++i)
        if (strcmp(nom, mois[i]) == 0) break;
    if (i == sizeof mois / sizeof mois[0]) return FICHIER_INCONNU;

    char chemin[64];
    int nb = snprintf(chemin, sizeof chemin, "mois/%s", mois[i]);
    if (nb < 0 || (size_t)nb >= sizeof chemin) return FICHIER_ERREUR;
    /* O_NOFOLLOW refuse un lien symbolique final ; O_NONBLOCK evite
     * un blocage a l'ouverture d'un tube nomme. On ne sert que des
     * fichiers ordinaires, jamais les repertoires ou fichiers speciaux. */
    int f = open(chemin, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    if (f < 0) return errno == ENOENT ? FICHIER_ABSENT : FICHIER_ERREUR;
    struct stat s;
    if (fstat(f, &s) < 0 || !S_ISREG(s.st_mode) || s.st_size < 0) {
        close(f);
        return FICHIER_ERREUR;
    }
    if (s.st_size > (off_t)TAILLE_MAX) {
        close(f);
        return FICHIER_TROP_GRAND;
    }
    *fd = f;
    *taille = (size_t)s.st_size;
    return FICHIER_OK;
}
#endif
