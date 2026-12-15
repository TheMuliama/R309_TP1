R3.09 - TP3 : serveur TCP iteratif multi-mode P1/P2
=================================================
CANEVAS ETUDIANT - a completer en suivant les questions du sujet.
Les fonctions TODO sont volontairement incompletes.
La compilation doit reussir ; plusieurs tests doivent echouer au depart.
Ne pas modifier les tests pour les faire reussir.

Prérequis : Linux, gcc, CMake, make, Python 3 ; GNU indent pour la
cible d'indentation ; Netcat OpenBSD, strace et Wireshark pour les
experiences manuelles. Les outils doivent etre installes sur le poste
par l'administrateur si necessaire. Ne pas lancer Wireshark en root.

Compiler depuis la racine du repertoire de cette archive :
  cmake -S . -B .cmake-build -DCMAKE_C_FLAGS=-Werror
  cmake --build .cmake-build
  ctest --test-dir .cmake-build -V
ou pour un bilan detaille directement :
  python3 tests_tp3.py build
Indentation :
  cmake --build .cmake-build --target indent
Equivalent si vous choisissez la configuration dans le repertoire
source : cmake . ; make ; make test ; make indent.
Ne pas melanger les deux methodes dans la meme copie du projet.
Les fichiers *_indent.c ne sont pas compiles et les sources sont conservees.

Terminal A : ./build/server P1 127.0.0.1 5225
Terminal B : ./build/client_p1 127.0.0.1 5225
Saisir UPPER bonjour, LEN abc, QUIT, chacun termine par Entree.
Autre exemple : printf 'UPPER bonjour\nLEN abc\nQUIT\n' | nc -w 3 127.0.0.1 5225
Arreter le serveur (Ctrl-C) avant de demarrer en P2 :
  ./build/server P2 127.0.0.1 5225
  printf 'ADD 2 3\nDIV 5 0\nQUIT\n' | ./build/client_p2 127.0.0.1 5225
Les menus et diagnostics vont sur stderr, les reponses LF sur stdout.
P1/P2 sont des modes choisis au lancement du serveur, pas des commandes.

Le contrat normatif est dans le sujet DocBook du TP3. ASCII imprimable,
LF, 255 octets maximum avant LF, une reponse par ligne ; ERR ne termine
pas la connexion ; QUIT exact => BYE puis fermeture. Les cas de fin de
flux avant LF n'engendrent pas de reponse. Les lignes invalides ou trop
longues sont ignorees jusqu'au LF puis une erreur est renvoyee.
Le client est sequentiel : envoi d'une commande puis lecture de sa
reponse. Le serveur traite egalement les commandes groupees.

Fichiers modifies par les etudiants : src/lignes.c (read_octet),
src/server_p1_p2.c (traiter_client), src/protocole.c (traiter_p1,
traiter_p2), src/client_commun.c (dialogue). Les autres fonctions,
les prototypes, les deux petits main et les tests sont fournis.

Tests : A01-A02 (arguments et tampon deterministe), P101-P128,
P201-P222 (protocole et clients), C01-C08 (serveurs Python de test).
60 cas, un bilan reussi/echec. Tests sur ports locaux dynamiques ;
les decoupages des appels send ne sont pas des frontieres TCP garanties.
Le test_lecteur precharge le tampon pour verifier la conservation du suffixe.
Pas de dependance aux clients des autres etudiants, pas de droits root.

Limites : serveur iteratif bloquant, sans delai maximal par client ;
un client silencieux peut retarder le suivant. Essais exclusivement en
boucle locale ou sur le reseau de TP autorise. Utiliser timeout pour
les essais scriptes et interrompre les connexions oubliees. La date est
celle du serveur (heure locale). Les nombres utilisent la locale C.
Les tests ne prouvent pas l'absence de tout defaut et ne remplacent pas
les traces strace/Wireshark ni la validation d'interoperabilite au TP4.
