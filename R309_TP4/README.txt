R3.09 - TP4 (2 h) : interopérabilité, diagnostic et validation
============================================================
Archive à distribuer aux étudiants, avec le sujet DocBook/PDF.
Prérequis : Linux, GCC, make, CMake, Python 3 (bibliothèque standard),
Netcat OpenBSD, Wireshark et strace selon les droits du poste de TP.
Aucun logiciel Python supplémentaire, aucun lancement en root.

1. Préparer deux jeux de sources distincts des TP2 et TP3 :
   R309_TP4/A/TP2, R309_TP4/A/TP3, R309_TP4/B/TP2, R309_TP4/B/TP3.
   Échanger les sources, non les exécutables ; prendre des copies propres.
   A/TP2 contient mois/ et les programmes C du TP2 ; A/TP3 contient
   src/, CMakeLists.txt et le programme de test du TP3. Idem sous B.
   Les contrats restent ceux des TP précédents.
   Depuis R309_TP4/ :
     mkdir -p preuves
     make -C A/TP2 CFLAGS='-std=c11 -Wall -Wextra -Wpedantic -Werror -g'
     cmake -S A/TP3 -B A/TP3/.cmake-build -DCMAKE_C_FLAGS=-Werror
     cmake --build A/TP3/.cmake-build
   Refaire avec B. Un projet non prêt peut être remplacé par une version
   de secours fournie par l'enseignant ; identifier la substitution.

2. Essais croisés (les serveurs sont lancés et arrêtés par le script) :
     python3 audit_tp4.py croise A B preuves/A_vers_B
     python3 audit_tp4.py croise B A preuves/B_vers_A
   Premier chemin : client, second : serveur. Port local dynamique.
   Les cinq essais par sens sont F_mars, F_avril, F_inconnu, P1 et P2.
   Les sorties, attendus, entrées, diagnostics, commandes et codes retour
   sont enregistrés dans le dossier de preuves. F_inconnu vérifie le code
   d'erreur et stdout vide, pas le code ERR exact du serveur : voir Q5.
   En cas de redémarrage impossible : consulter les fichiers .incident
   et .serveur.log. Choisir un dossier de preuves vide à chaque relance.
   Code global 0 : cinq réussites ; 1 : échec ou essai non réalisé ;
   2 : erreur d'utilisation. La réussite ne certifie pas tous les cas.

3. Banc de diagnostic : un seul cas par groupe de deux binômes.
   D'abord observer en boîte noire, puis lire le code et modifier une copie.
   Terminal A, choisir une seule commande :
     python3 banc_tp4.py A 5335   (F : fichier mars)
     python3 banc_tp4.py B 5335   (P1 : UPPER, LEN abc, QUIT)
     python3 banc_tp4.py C 5335   (P2 : ADD 2 3, QUIT)
   Terminal B : le client C adapté (voir le sujet). Pour chaque nouvel
   essai, relancer le banc, qui traite UNE connexion puis se termine.
   Refaire avec la sonde indépendante, par exemple pour A :
     python3 audit_tp4.py sonde F 5335 preuves/sonde_A
   Pour B utiliser P1 ; pour C utiliser P2. Le port 5335 doit être libre.
   Attendre l'indication d'écoute du banc avant de lancer un client.
   Ne pas employer un test de connexion nc -z sur le banc : cela consomme
   son unique connexion. Le banc n'attend pas indéfiniment (60 s accept,
   5 s par opération de socket). Arrêter avec Ctrl-C en cas de besoin.
   Les sondes vérifient les octets et EOF indépendamment du client C.
   Pour sonder un vrai serveur de fichiers (et non le banc A), on peut
   préciser --fichier chemin/vers/mois/mars, qui fournit les octets attendus.
   Les sondes ne constituent pas une suite exhaustive de conformité.

4. Captures/diagnostic sur lo : tcp.port == 5335 ; Follow TCP Stream.
   Conserver avant/après, corriger une copie, relancer les mêmes essais,
   référencer les preuves et renseigner le Google Docs du groupe de TD.
   Ne pas modifier les attendus des scripts pour faire réussir les essais.
