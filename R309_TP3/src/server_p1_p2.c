#include "protocole.h"

/* TODO Q4 : traiter plusieurs lignes, distinguer les six retours
 * de next_line, envoyer une reponse par ligne ; ne fermer qu'apres
 * QUIT ou fin/erreur de communication. */
static void traiter_client(int cfd, mode_t_tp mode)
{
    lecteur_t lecteur = {0};
    char line[CMD_CAP], resp[RESP_CAP];
    if (next_line(cfd, &lecteur, line, sizeof line) != LIGNE_OK) return;
    (void)traiter_commande(mode, line, resp);
    if (send_all(cfd, resp, strlen(resp)) < 0) perror("send");
}

/* Partie reseau fournie, reprise de l'architecture des TP1 et TP2. */
int main(int argc, char **argv)
{
    unsigned long port;
    if (argc != 4 || (strcmp(argv[1], "P1") && strcmp(argv[1], "P2")) ||
        number(argv[3], 1, 65535, &port) < 0) {
        fprintf(stderr, "Usage : %s P1|P2 adresse_ip port\n", argv[0]);
        return EXIT_FAILURE;
    }
    mode_t_tp mode = strcmp(argv[1], "P1") == 0 ? P1 : P2;
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_port = htons((uint16_t)port);
    if (inet_pton(AF_INET, argv[2], &a.sin_addr) != 1) {
        fprintf(stderr, "Adresse IPv4 invalide\n"); return EXIT_FAILURE;
    }
    int lfd = socket(AF_INET, SOCK_STREAM, 0);
    if (lfd < 0) { perror("socket"); return EXIT_FAILURE; }
    int on = 1;
    if (setsockopt(lfd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on) < 0 ||
        bind(lfd, (struct sockaddr *)&a, sizeof a) < 0 || listen(lfd, 5) < 0) {
        perror("setsockopt/bind/listen"); close(lfd); return EXIT_FAILURE;
    }
    fprintf(stderr, "Mode %s ; ecoute %s:%lu ; lfd=%d\n%s\n",
            argv[1], argv[2], port, lfd, menu(mode));
    for (;;) {
        fprintf(stderr, "... Attente de connexion ...\n");
        struct sockaddr_in peer;
        socklen_t len = sizeof peer;
        int cfd = accept(lfd, (struct sockaddr *)&peer, &len);
        if (cfd < 0 && errno == EINTR) continue;
        if (cfd < 0) { perror("accept"); break; }
        char ip[INET_ADDRSTRLEN];
        if (inet_ntop(AF_INET, &peer.sin_addr, ip, sizeof ip))
            fprintf(stderr, "Client %s:%u ; cfd=%d\n", ip,
                    (unsigned)ntohs(peer.sin_port), cfd);
        traiter_client(cfd, mode);
        close(cfd);
    }
    close(lfd);
    return EXIT_FAILURE;
}
