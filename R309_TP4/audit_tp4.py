#!/usr/bin/env python3
"""TP4 : essais croises locaux et sondes independantes (Python 3 standard).
Les commandes ne sont lancees que dans les repertoires de TP choisis.
Chaque essai compare des octets, et conserve les sorties et les diagnostics.
"""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

HOST = '127.0.0.1'
DELAI = 5
# Chaque paire contient les requetes exactes et les reponses de la specification.
P1 = (b'UPPER bonjour\nLEN a b\nUPPER\nLOWER ABC\nQUIT\n',
      b'OK BONJOUR\nOK 3\nERR missing_arg\nOK abc\nBYE\n')
P2 = (b'ADD 2 3\nDIV 5 0\nMUL 2.5 4\nQUIT\n',
      b'OK 5.000000\nERR div0\nOK 10.000000\nBYE\n')
SONDES = {
    'F': (b'mars\n', b'OK 3\n31\n'),
    'P1': (b'UPPER\nLEN abc\nQUIT\n', b'ERR missing_arg\nOK 3\nBYE\n'),
    'P2': (b'ADD 2 3\nQUIT\n', b'OK 5.000000\nBYE\n'),
}


def empreinte(data):
    return hashlib.sha256(data).hexdigest()


def enregistrer(dossier, nom, requete, attendu, observe, diagnostic, verdict, **infos):
    dossier.mkdir(parents=True, exist_ok=True)
    for suffixe, data in [('entree', requete), ('attendu', attendu),
                          ('sortie', observe), ('stderr', diagnostic)]:
        (dossier / (nom + '.' + suffixe)).write_bytes(data)
    bilan = dict(test=nom, verdict=verdict, taille_attendue=len(attendu),
                 taille_observee=len(observe), sha256_attendu=empreinte(attendu),
                 sha256_observe=empreinte(observe), **infos)
    (dossier / (nom + '.json')).write_text(json.dumps(bilan, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{nom}: {verdict}', flush=True)
    return verdict == 'OK'


def port_libre():
    with socket.socket() as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def serveur(exe, arguments, cwd, dossier, mode):
    """Demarrer un processus de TP sur un port local, l'arreter dans tous les cas."""
    port = port_libre()
    commande = [str(exe), *arguments, str(port)]
    (dossier / f'{mode}.serveur.json').write_text(
        json.dumps(dict(commande=commande, cwd=str(cwd)), indent=2) + '\n', encoding='utf-8')
    with (dossier / f'{mode}.serveur.log').open('wb') as log:
        proc = subprocess.Popen(commande, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        try:
            fin = time.monotonic() + 3
            while True:
                if proc.poll() is not None:
                    raise RuntimeError(f'{mode}: serveur termine ({proc.returncode}), voir son journal')
                try:
                    with socket.create_connection((HOST, port), timeout=.15):
                        pass  # session vide; les serveurs TP2/TP3 doivent la supporter
                    break
                except OSError:
                    if time.monotonic() >= fin:
                        raise RuntimeError(f'{mode}: serveur non joignable, voir son journal')
                    time.sleep(.05)
            yield port
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def client_test(dossier, nom, exe, args, cwd, requete, attendu, succes=True):
    cmd = [str(exe), *args]
    try:
        r = subprocess.run(cmd, input=requete, capture_output=True, cwd=cwd, timeout=DELAI)
        code_ok = r.returncode == 0 if succes else r.returncode > 0
        ok = code_ok and r.stdout == attendu
        return enregistrer(dossier, nom, requete, attendu, r.stdout, r.stderr,
                            'OK' if ok else 'ECHEC', commande=cmd, cwd=str(cwd),
                            retour=r.returncode, succes_attendu=succes)
    except subprocess.TimeoutExpired as e:
        return enregistrer(dossier, nom, requete, attendu, e.stdout or b'', e.stderr or b'',
                            'DELAI', commande=cmd, cwd=str(cwd), retour=None)
    except OSError as e:
        return enregistrer(dossier, nom, requete, attendu, b'', str(e).encode(),
                            'ERREUR OUTIL', commande=cmd, cwd=str(cwd), retour=None)


def croise(c, s, dossier):
    c, s, dossier = c.resolve(), s.resolve(), dossier.resolve()
    if c == s:
        print('Attention : meme projet, il s agit seulement d un test local.', file=sys.stderr)
    dossier.mkdir(parents=True, exist_ok=True)
    # Ne pas melanger les resultats de deux executions.
    if any(dossier.iterdir()):
        raise ValueError(f'{dossier} doit etre vide; choisir un nouveau dossier de preuves')
    resultats = []
    c2, s2, c3, s3 = c/'TP2', s/'TP2', c/'TP3', s/'TP3'
    try:
        with serveur(s2/'serveur', [], s2, dossier, 'F') as port:
            for mois in ('mars', 'avril'):
                attendu = (s2/'mois'/mois).read_bytes()
                resultats.append(client_test(dossier, 'F_'+mois, c2/'client',
                                              [HOST,str(port),mois,'2'], c2, b'', attendu))
            resultats.append(client_test(dossier, 'F_inconnu', c2/'client',
                                          [HOST,str(port),'inconnu'], c2, b'', b'', False))
    except (OSError, RuntimeError) as e:
        (dossier/'F.incident').write_text(str(e)+'\n', encoding='utf-8')
        print(f'F: NON REALISE ({e})')
        resultats.append(False)
    for mode, (requete, attendu) in [('P1', P1), ('P2', P2)]:
        try:
            with serveur(s3/'build'/'server', [mode,HOST], s3, dossier, mode) as port:
                resultats.append(client_test(dossier, mode, c3/'build'/('client_'+mode.lower()),
                                              [HOST,str(port)], c3, requete, attendu))
        except (OSError, RuntimeError) as e:
            (dossier/(mode+'.incident')).write_text(str(e)+'\n', encoding='utf-8')
            print(f'{mode}: NON REALISE ({e})')
            resultats.append(False)
    print(f'Bilan: {sum(resultats)}/{len(resultats)} essais executes avec succes; 5 attendus.')
    return 0 if len(resultats)==5 and all(resultats) else 1


def sonde(mode, port, dossier, fichier=None):
    requete, attendu = SONDES[mode]
    if fichier is not None:
        contenu = fichier.read_bytes()
        if len(contenu) > 1048576:
            raise ValueError('Le fichier de reference doit respecter la taille maximale TP2.')
        attendu = f'OK {len(contenu)}\n'.encode() + contenu
    # Envoi groupe, puis demi-fermeture: il n'y aura plus de requetes.
    # TCP ne garantit pas que les octets arrivent en un seul recv().
    observe = bytearray()
    erreur = ''
    try:
        with socket.create_connection((HOST, port), timeout=DELAI) as sock:
            sock.settimeout(DELAI)
            sock.sendall(requete)
            sock.shutdown(socket.SHUT_WR)
            # Borner aussi la duree totale et la taille de la reponse.
            fin = time.monotonic() + DELAI
            while True:
                reste = fin - time.monotonic()
                if reste <= 0:
                    raise TimeoutError('delai total depasse')
                sock.settimeout(reste)
                bloc = sock.recv(4096)
                if not bloc:
                    break
                observe.extend(bloc)
                if len(observe) > len(attendu) + 4096:
                    raise ValueError('reponse trop volumineuse pour cette sonde')
    except (OSError, ValueError) as e:
        erreur = str(e)
    ok = not erreur and bytes(observe) == attendu
    ok = enregistrer(dossier, 'sonde_'+mode, requete, attendu, bytes(observe),
                     erreur.encode(), 'OK' if ok else 'ECHEC', port=port,
                     eof_normal=not erreur)
    print('Attendu :', repr(attendu[:200]), f'({len(attendu)} octets)')
    print('Observe :', repr(bytes(observe[:200])), f'({len(observe)} octets)')
    if erreur:
        print('Incident :', erreur)
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    a = sub.add_parser('croise', help='deux dossiers contenant chacun TP2/ et TP3/')
    a.add_argument('client', type=Path)
    a.add_argument('serveur', type=Path)
    a.add_argument('preuves', type=Path)
    a = sub.add_parser('sonde', help='tester directement un serveur deja lance sur la boucle locale')
    a.add_argument('mode', choices=SONDES)
    a.add_argument('port', type=int)
    a.add_argument('preuves', type=Path)
    a.add_argument('--fichier', type=Path, help='contenu attendu de mars, mode F seulement')
    ns = p.parse_args()
    try:
        if ns.action == 'croise':
            return croise(ns.client, ns.serveur, ns.preuves)
        if not 1 <= ns.port <= 65535 or (ns.fichier and ns.mode != 'F'):
            p.error('port de 1 a 65535; --fichier uniquement en mode F')
        if ns.preuves.exists() and any(ns.preuves.iterdir()):
            p.error('choisir un dossier de preuves vide')
        return sonde(ns.mode, ns.port, ns.preuves, ns.fichier)
    except (OSError, ValueError) as e:
        print(f'Erreur: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
