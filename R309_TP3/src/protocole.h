#ifndef PROTOCOLE_H
#define PROTOCOLE_H
#include "lignes.h"

typedef enum { P1, P2 } mode_t_tp;
const char *menu(mode_t_tp mode);
/* Retour 1 : QUIT valide, 0 : poursuivre. Reponse terminee par LF.
 * resp a toujours une capacite RESP_CAP. */
int traiter_commande(mode_t_tp mode, char *line, char resp[RESP_CAP]);
#endif
