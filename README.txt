R3.09 - TP1 : sources de demonstration TCP
=========================================
Ces trois fichiers C sont identiques aux programmes TCP du CM et du cours.
Les sources sont fournies pour experimentation ; le sujet TP1 est fourni
separement par l'enseignant. Les anomalies doivent etre creees uniquement
dans des copies, comme indique dans le sujet.

Compilation : make
Terminal A : ./serveur 5225
Terminal B : ./client 127.0.0.1 5225 mars
Terminal C : ss -ltn 'sport = :5225'
Arret du serveur : Ctrl-C dans A.

Outils : GCC, Make, iproute2, strace, Netcat, Wireshark et utilitaires Linux.
Travailler sur sa boucle locale ou le reseau de TP autorise. Le serveur
ne connait que mars et ecoute par defaut sur 127.0.0.1.
Le client accepte un argument facultatif de 1 a 256 octets pour limiter
chaque lecture du corps de la reponse. Les messages de diagnostic sont
sur stderr ; le corps de la reponse est sur stdout.
