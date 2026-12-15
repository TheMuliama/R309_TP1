#include "client_commun.h"

/* Lecture locale bornee : 255 caracteres + LF + NUL. Une commande
 * doit etre ASCII imprimable, terminee par LF. fgetc distingue NUL/EOF.
 * En cas de saisie invalide, le client quitte avec un code non nul. */
static int saisie(char line[CMD_CAP + 1])
{
    size_t n = 0;
    int c;
    while ((c = fgetc(stdin)) != EOF) {
        if (c == '\n') { line[n++] = '\n'; line[n] = '\0'; return 1; }
        if (c < 32 || c > 126 || n == CMD_CAP - 1) return -1;
        line[n++] = (char)c;
    }
    return ferror(stdin) || n != 0 ? -1 : 0;
}

/* Reponse valide au niveau de son enveloppe (pas du calcul lui-meme).
 * QUIT impose BYE ; pour les autres commandes, BYE est inattendu. */
static int enveloppe(const char *resp, int quit)
{
    if (quit) return strcmp(resp, "BYE") == 0;
    return (strncmp(resp, "OK ", 3) == 0 && resp[3] != '\0') ||
           (strncmp(resp, "ERR ", 4) == 0 && resp[4] != '\0');
}

/* TODO Q10 : transformer ce dialogue d'une commande en une session.
 * Reutiliser le meme lecteur et la meme socket. Verifier BYE + EOF. */
static int dialogue(int fd)
{
    lecteur_t lecteur = {0};
    char commande[CMD_CAP + 1], resp[RESP_CAP];
    int rc = saisie(commande);
    if (rc == 0) return EXIT_SUCCESS;
    if (rc < 0) {
        fprintf(stderr, "Saisie invalide ou incomplete\n");
        return EXIT_FAILURE;
    }
    if (send_all(fd, commande, strlen(commande)) < 0) {
        perror("send"); return EXIT_FAILURE;
    }
    rc = next_line(fd, &lecteur, resp, sizeof resp);
    if (rc != LIGNE_OK || !enveloppe(resp, strcmp(commande, "QUIT\n") == 0)) {
        fprintf(stderr, "Reponse invalide ou incomplete\n"); return EXIT_FAILURE;
    }
    if (puts(resp) == EOF || fflush(stdout) == EOF) {
        perror("stdout"); return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}

int run_client(int argc, char **argv, mode_t_tp mode)
{
    unsigned long port;
    if (argc != 3 || number(argv[2], 1, 65535, &port) < 0) {
        fprintf(stderr, "Usage : %s adresse_ip port\n", argv[0]);
        return EXIT_FAILURE;
    }
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_port = htons((uint16_t)port);
    if (inet_pton(AF_INET, argv[1], &a.sin_addr) != 1) {
        fprintf(stderr, "Adresse IPv4 invalide\n"); return EXIT_FAILURE;
    }
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) { perror("socket"); return EXIT_FAILURE; }
    if (connect(fd, (struct sockaddr *)&a, sizeof a) < 0) {
        perror("connect"); close(fd); return EXIT_FAILURE;
    }
    fprintf(stderr, "%s\n", menu(mode));
    int rc = dialogue(fd);
    close(fd);
    return rc;
}
