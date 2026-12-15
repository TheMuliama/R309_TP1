#include "common.h"

int main(int argc, char **argv)
{
    unsigned long port, bloc = 256;
    if (argc < 4 || argc > 5 || number(argv[2], 1, 65535, &port) < 0 ||
        (argc == 5 && number(argv[4], 1, 256, &bloc) < 0)) {
        fprintf(stderr, "Usage : %s IPv4 port mois [taille_bloc_1_a_256]\n",
                argv[0]);
        return EXIT_FAILURE;
    }
    /* On interdit toute injection d'un LF dans la requete d'une seule ligne. */
    if (!argv[3][0] || strlen(argv[3]) > 32) return EXIT_FAILURE;
    for (const char *p = argv[3]; *p; ++p) {
        if (*p < 'a' || *p > 'z') {
            fprintf(stderr, "Nom attendu en minuscules ASCII\n");
            return EXIT_FAILURE;
        }
    }
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_port = htons((uint16_t)port);
    if (inet_pton(AF_INET, argv[1], &a.sin_addr) != 1) {
        fprintf(stderr, "Adresse IPv4 invalide\n"); return EXIT_FAILURE;
    }
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) { perror("socket"); return EXIT_FAILURE; }
    int result = EXIT_FAILURE;
    if (connect(fd, (struct sockaddr *)&a, sizeof a) < 0) {
        perror("connect"); goto fin;
    }
    char requete[64];
    int n = snprintf(requete, sizeof requete, "%s\n", argv[3]);
    if (n < 0 || (size_t)n >= sizeof requete) goto fin;
    if (send_all(fd, requete, (size_t)n) < 0) { perror("send"); goto fin; }

    char entete[64];
    if (read_line(fd, entete, sizeof entete) != 1) {
        fprintf(stderr, "En-tete absent ou invalide\n"); goto fin;
    }
    unsigned long reste;
    if (strncmp(entete, "OK ", 3) != 0 ||
        number(entete + 3, 0, 1048576, &reste) < 0) {
        fprintf(stderr, "Reponse rejetee : %s\n", entete); goto fin;
    }
    fprintf(stderr, "En-tete : %s\n", entete);
    char buf[256];
    /* Lire exactement la longueur annoncee, meme si TCP la livre en morceaux.
     * Le parametre bloc permet de reproduire les lectures partielles. */
    while (reste > 0) {
        size_t demande = reste < bloc ? (size_t)reste : (size_t)bloc;
        ssize_t nb = recv(fd, buf, demande, 0);
        if (nb < 0 && errno == EINTR) continue;
        if (nb < 0) { perror("recv"); goto fin; }
        if (nb == 0) { fprintf(stderr, "EOF premature\n"); goto fin; }
        fprintf(stderr, "recv : %zd octet(s) sur %zu demande(s)\n", nb, demande);
        if (fwrite(buf, 1, (size_t)nb, stdout) != (size_t)nb) goto fin;
        reste -= (unsigned long)nb;
    }
    /* TP2 - A COMPLETER : verifier la fin du flux (aucun octet
     * supplementaire) et le resultat de fflush(stdout) avant le succes. */
    result = EXIT_SUCCESS;
fin:
    close(fd);
    return result;
}
