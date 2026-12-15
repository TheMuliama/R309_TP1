#!/usr/bin/env python3
"""Banc de pannes TP4. Trois services volontairement limites a leurs scenarios.
Observer d'abord comme des boites noires, puis examiner le code.
Une seule connexion par execution; boucle locale uniquement, delais bornes.
Ce ne sont PAS des serveurs complets des TP2 et TP3.
"""
import argparse
import socket
import sys


def session(conn, cas):
    with conn.makefile('rb') as flux:
        if cas == 'A':
            # Scenario F: le mois de mars.
            if flux.readline(257) == b'mars\n':
                conn.sendall(b'OK 3\n3')
            return
        if cas == 'B':
            # Scenario P1: UPPER sans argument, puis LEN abc, puis QUIT.
            if flux.readline(257) == b'UPPER\n':
                conn.sendall(b'ERR missing_arg\n')
                # Terminer l'emission sans abandonner les octets deja envoyes
                # par la sonde, pour rendre le cas reproductible.
                conn.shutdown(socket.SHUT_WR)
                while flux.read(256):
                    pass
            return
        if cas == 'C':
            # Scenario P2: ADD 2 3 puis QUIT.
            if flux.readline(257) == b'ADD 2 3\n':
                conn.sendall(b'OK 5.00\n')
                if flux.readline(257) == b'QUIT\n':
                    conn.sendall(b'BYE\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cas', choices=['A','B','C'])
    p.add_argument('port', type=int, nargs='?', default=5335)
    args = p.parse_args()
    if not 1 <= args.port <= 65535:
        p.error('port invalide')
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(('127.0.0.1', args.port))
        srv.listen(1)
        srv.settimeout(60)
        print(f'Cas {args.cas}: ecoute 127.0.0.1:{args.port}, une session', flush=True)
        try:
            conn, peer = srv.accept()
            with conn:
                conn.settimeout(5)
                print(f'Client {peer}', flush=True)
                session(conn, args.cas)
        except OSError as e:
            print(f'Fin sur incident: {e}', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
