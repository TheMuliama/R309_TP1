R3.09 - TP2 (3 heures) : serveur de fichiers TCP
================================================

Ce dossier contient le canevas étudiant du TP2, à compléter avec le sujet.
Les sources client.c et serveur.c reprennent les programmes du TP1.
common.h est inchangé ; fichiers.h est fourni et ne doit pas être réécrit.
Les emplacements de modification sont marqués TP2 dans les deux programmes.
Les douze fichiers originaux de mois/ utilisent UTF-8 et des fins de ligne LF.

Prérequis : Linux, GCC, Make, Python 3 (bibliothèque standard), Netcat,
iproute2, Wireshark (capture autorisée), utilitaires GNU usuels.

    make
    ./serveur 5225                   # dans le terminal A
    ./client 127.0.0.1 5225 mars     # dans le terminal B
    make test                       # serveur de test indépendant

Le port 5225 doit être libre. Le serveur lit le répertoire mois/ du
répertoire courant. Par défaut, il n'écoute que sur 127.0.0.1.
La taille maximale de fichier est 1048576 octets (1 Mio).
Les diagnostics sont sur stderr ; le corps reçu est écrit sur stdout.
Les appels réseau sont bloquants ; utiliser timeout pour les essais manuels.

Contrat à respecter (détaillé dans le sujet) :
  Requête : nom de mois ASCII en minuscules, suivi de LF.
  Succès  : OK N\n puis exactement N octets ; fermeture du serveur.
  Erreurs : ERR invalid\n, ERR unknown\n, ERR missing\n,
            ERR too_large\n ou ERR io\n ; aucun corps.
  Après OK, en cas d'erreur, interrompre le transfert sans insérer de ERR.
  Le client doit vérifier la longueur, EOF et les erreurs d'écriture.

Le canevas est compilable, mais le serveur ne connaît encore que mars
et le client ne vérifie pas encore la fin exacte du flux ni fflush(stdout).
Des échecs de make test sont donc normaux avant modification.
Le script utilise des fichiers temporaires et des ports locaux attribués
pour les essais ; il ne modifie pas vos fichiers mois/ d'origine.
Ne pas remplacer un fichier original par un cas de test volontairement faux.
Conserver les preuves, le code et les conclusions dans le Google Docs commun.
