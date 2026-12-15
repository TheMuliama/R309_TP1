#include "protocole.h"
#include <math.h>
#include <time.h>

const char *menu(mode_t_tp mode)
{
    return mode == P1 ? "DATE | UPPER texte | LOWER texte | LEN texte | QUIT"
                      : "ADD a b | SUB a b | MUL a b | DIV a b | QUIT";
}

/* Utilitaire fourni : verifie aussi la valeur de retour de snprintf.
 * Le tableau destination appartient a l'appelant, capacite RESP_CAP. */
static void message(char resp[RESP_CAP], const char *s)
{
    int n = snprintf(resp, RESP_CAP, "%s", s);
    if (n < 0 || (size_t)n >= RESP_CAP)
        (void)snprintf(resp, RESP_CAP, "ERR range\n");
}

static void date_serveur(char resp[RESP_CAP])
{
    char date[32];
    time_t t = time(NULL);
    struct tm tm;
    if (t == (time_t)-1 || localtime_r(&t, &tm) == NULL ||
        strftime(date, sizeof date, "%Y-%m-%d %H:%M:%S", &tm) == 0) {
        message(resp, "ERR io\n");
        return;
    }
    int n = snprintf(resp, RESP_CAP, "OK %s\n", date);
    if (n < 0 || (size_t)n >= RESP_CAP) message(resp, "ERR io\n");
}

static void traiter_p1(const char *cmd, const char *arg, char resp[RESP_CAP])
{
    if (strcmp(cmd, "DATE") == 0) {
        if (arg != NULL) message(resp, "ERR syntax\n");
        else date_serveur(resp);
        return;
    }
    /* TODO Q6 : UPPER, LOWER, LEN, argument manquant ; verifier snprintf. */
    message(resp, "ERR unknown\n");
}

/* FOURNI : grammaire decimale, puis conversion controlee en double.
 * 0 = succes, -1 = syntaxe, -2 = hors plage de strtod (ERANGE).
 * Le programme conserve la locale C, donc le separateur est un point. */
static int digit(char c) { return c >= '0' && c <= '9'; }
static int decimal(const char *s, double *out)
{
    const char *p = s;
    if (*p == '+' || *p == '-') ++p;
    if (!digit(*p)) return -1;
    while (digit(*p)) ++p;
    if (*p == '.') {
        ++p;
        if (!digit(*p)) return -1;
        while (digit(*p)) ++p;
    }
    if (*p == 'e' || *p == 'E') {
        ++p;
        if (*p == '+' || *p == '-') ++p;
        if (!digit(*p)) return -1;
        while (digit(*p)) ++p;
    }
    if (*p != '\0') return -1;
    errno = 0;
    char *end;
    double n = strtod(s, &end);
    if (*end) return -1;
    if (errno == ERANGE || !isfinite(n)) return -2;
    *out = n;
    return 0;
}

/* FOURNI : deux operandes et un espace separateur, sans espaces superflus.
 * arg pointe vers une ligne modifiable, deja validee par next_line. */
static int deux_nombres(char *arg, double *a, double *b)
{
    if (arg == NULL) return -1;
    char *sep = strchr(arg, ' ');
    if (sep == NULL) return -1;
    *sep = '\0';
    int r1 = decimal(arg, a);
    int r2 = decimal(sep + 1, b);
    if (r1 == -1 || r2 == -1) return -1;
    if (r1 == -2 || r2 == -2) return -2;
    return 0;
}

static void traiter_p2(const char *cmd, char *arg, char resp[RESP_CAP])
{
    /* TODO Q8 : distinguer operateur inconnu et arguments incorrects,
     * effectuer le calcul, traiter division par zero et resultat non fini,
     * produire une reponse a six decimales (snprintf). */
    (void)cmd;
    double a, b;
    int rc = deux_nombres(arg, &a, &b);
    if (rc != 0) message(resp, rc == -1 ? "ERR syntax\n" : "ERR range\n");
    else message(resp, "ERR unknown\n");
}

int traiter_commande(mode_t_tp mode, char *line, char resp[RESP_CAP])
{
    /* Le premier espace separe la commande du contenu. P1 preserve
     * tout ce qui suit ; P2 verifie sa grammaire dans deux_nombres. */
    char *arg = strchr(line, ' ');
    if (arg) *arg++ = '\0';
    if (*line == '\0') {
        message(resp, "ERR syntax\n");
        return 0;
    }
    if (strcmp(line, "QUIT") == 0) {
        if (arg != NULL) { message(resp, "ERR syntax\n"); return 0; }
        message(resp, "BYE\n");
        return 1;
    }
    if (mode == P1) traiter_p1(line, arg, resp);
    else traiter_p2(line, arg, resp);
    return 0;
}
