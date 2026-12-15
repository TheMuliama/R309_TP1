#include "common.h"
#include "fichiers.h"

/* TP2 - A MODIFIER : remplacer le traitement de demonstration par
 * le service de fichiers conforme au contrat du sujet.
 * La boucle d'acceptation et common.h sont conserves. */
static void traiter_client(int cfd)
{
    char requete[64];
    int rc = read_line(cfd, requete, sizeof requete);
    if (rc == 0) return; /* Le client a ferme sans envoyer de requete. */
    if (rc == -1) { perror("recv"); return; }
    const char *reponse = "ERR unknown\n";
    if (rc == 1) {
        fprintf(stderr, "Requete : %s\n", requete);
        if (strcmp(requete, "mars") == 0) reponse = "OK 3\n31\n";
    }
    if (send_all(cfd, reponse, strlen(reponse)) < 0) perror("send");
}

int main(int argc, char **argv)
{
    unsigned long port;
    if (argc < 2 || argc > 3 || number(argv[1], 1, 65535, &port) < 0) {
        fprintf(stderr, "Usage : %s port [adresse_locale]\n", argv[0]);
        return EXIT_FAILURE;
    }
    const char *ip = argc == 3 ? argv[2] : "127.0.0.1";
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_port = htons((uint16_t)port);
    if (inet_pton(AF_INET, ip, &a.sin_addr) != 1) {
        fprintf(stderr, "Adresse IPv4 invalide\n"); return EXIT_FAILURE;
    }
    int lfd = socket(AF_INET, SOCK_STREAM, 0);
    if (lfd < 0) { perror("socket"); return EXIT_FAILURE; }
    int on = 1;
    if (setsockopt(lfd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on) < 0) {
        perror("setsockopt"); close(lfd); return EXIT_FAILURE;
    }
    if (bind(lfd, (struct sockaddr *)&a, sizeof a) < 0) {
        perror("bind"); close(lfd); return EXIT_FAILURE;
    }
    if (listen(lfd, 5) < 0) {
        perror("listen"); close(lfd); return EXIT_FAILURE;
    }
    fprintf(stderr, "Ecoute %s:%lu ; lfd=%d\n", ip, port, lfd);
    for (;;) {
        struct sockaddr_in peer;
        socklen_t len = sizeof peer;
        int cfd = accept(lfd, (struct sockaddr *)&peer, &len);
        if (cfd < 0 && errno == EINTR) continue;
        if (cfd < 0) { perror("accept"); break; }
        char peer_ip[INET_ADDRSTRLEN];
        if (inet_ntop(AF_INET, &peer.sin_addr, peer_ip, sizeof peer_ip))
            fprintf(stderr, "Client %s:%u ; cfd=%d\n", peer_ip,
                    (unsigned)ntohs(peer.sin_port), cfd);
        traiter_client(cfd);
        close(cfd); /* Ne pas fermer lfd : le serveur doit rester en ecoute. */
    }
    close(lfd);
    return EXIT_FAILURE;
}
