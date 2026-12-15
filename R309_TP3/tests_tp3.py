#!/usr/bin/env python3
"""Tests independants du client et du serveur, en boucle locale uniquement.
Chaque cas est autonome ; une temporisation borne les essais. Aucun paquet
n'est suppose correspondre a un appel recv. Les ports sont choisis localement.
"""
from contextlib import contextmanager
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time

BUILD = Path(sys.argv[1] if len(sys.argv) > 1 else 'build').resolve()
HOST = '127.0.0.1'
PASS = FAIL = 0


def check(name, f):
    global PASS, FAIL
    try:
        f()
        PASS += 1
        print('OK   ' + name, flush=True)
    except (AssertionError, OSError, subprocess.SubprocessError) as e:
        FAIL += 1
        print(f'ECHEC {name}: {e}', flush=True)


def expect(actual, expected):
    assert actual == expected, f'attendu {expected!r}, obtenu {actual!r}'


def reserve():
    s = socket.socket()
    s.bind((HOST, 0))
    return s


@contextmanager
def server(mode):
    with reserve() as s:
        port = s.getsockname()[1]
    proc = subprocess.Popen([str(BUILD / 'server'), mode, HOST, str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        limit = time.monotonic() + 2
        while True:
            if proc.poll() is not None:
                raise AssertionError('serveur termine avant connexion')
            try:
                with socket.create_connection((HOST, port), timeout=.2):
                    break
            except OSError:
                if time.monotonic() >= limit:
                    raise AssertionError('serveur non disponible')
                time.sleep(.02)
        yield port
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def exchange(port, chunks, delay=0, half_close=True):
    with socket.create_connection((HOST, port), timeout=1.5) as s:
        for chunk in chunks:
            s.sendall(chunk)
            if delay:
                time.sleep(delay)
        if half_close:
            try:
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass
        result = bytearray()
        while True:
            part = s.recv(4096)
            if not part:
                return bytes(result)
            result += part
            assert len(result) <= 65536, 'reponse excessive'


def session(port, requests, expected):
    expect(exchange(port, requests if isinstance(requests, list) else [requests]), expected)


def client(mode, port, data):
    return subprocess.run([str(BUILD / ('client_' + mode.lower())), HOST, str(port)],
                          input=data, capture_output=True, timeout=3)


def client_ok(mode, port, data, expected):
    r = client(mode, port, data)
    expect(r.returncode, 0)
    expect(r.stdout, expected)


def fake(mode, data, script, expected=None, good=True):
    """Serveur de test Python : impose un dialogue sur UNE connexion.
    script : liste (requete exacte attendue, morceaux de reponse)."""
    with reserve() as listener:
        port = listener.getsockname()[1]
        listener.listen(1)
        listener.settimeout(2)
        errors = []

        def run():
            try:
                with listener.accept()[0] as s:
                    s.settimeout(2)
                    with s.makefile('rb') as stream:
                        for req, chunks in script:
                            expect(stream.readline(), req)
                            for chunk in chunks:
                                s.sendall(chunk)
                                time.sleep(.01)
            except (OSError, AssertionError) as e:
                errors.append(str(e))

        t = threading.Thread(target=run, daemon=True)
        t.start()
        try:
            r = client(mode, port, data)
        finally:
            t.join(timeout=3)
        assert not t.is_alive(), 'serveur de test bloque'
        assert not errors, '; '.join(errors)
        if good:
            expect(r.returncode, 0)
        else:
            assert r.returncode != 0, 'le client accepte une violation du protocole'
        if expected is not None:
            expect(r.stdout, expected)


def invalid_args():
    for args in [('P3', HOST, '5225'), ('P1', 'invalide', '5225'),
                 ('P1', HOST, '0'), ('P1', HOST, '65536')]:
        r = subprocess.run([str(BUILD/'server'), *args], capture_output=True, timeout=2)
        assert r.returncode != 0, f'arguments invalides acceptes : {args}'


def reader_test():
    r = subprocess.run([str(BUILD/'test_lecteur')], timeout=2)
    expect(r.returncode, 0)


check('A01 - arguments serveur', invalid_args)
check('A02 - conservation deterministe du suffixe en tampon', reader_test)

with server('P1') as port:
    def p1(req, expected):
        return lambda: session(port, req, expected)
    def date():
        result = exchange(port, [b'DATE\n'])
        assert re.fullmatch(rb'OK \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\n', result), result
    check('P101 - DATE (format)', date)
    check('P102 - UPPER', p1(b'UPPER bonjour\n', b'OK BONJOUR\n'))
    check('P103 - LOWER', p1(b'LOWER BONJOUR\n', b'OK bonjour\n'))
    check('P104 - LEN avec espaces', p1(b'LEN a b \n', b'OK 4\n'))
    check('P105 - preservation des espaces', p1(b'UPPER  a b \n', b'OK  A B \n'))
    check('P106 - argument absent', p1(b'UPPER\n', b'ERR missing_arg\n'))
    check('P107 - argument vide', p1(b'LEN \n', b'ERR missing_arg\n'))
    check('P108 - commande inconnue', p1(b'INCONNUE\n', b'ERR unknown\n'))
    check('P109 - mauvaise casse', p1(b'upper abc\n', b'ERR unknown\n'))
    check('P110 - commande du mauvais mode', p1(b'ADD 2 3\n', b'ERR unknown\n'))
    check('P111 - argument DATE interdit', p1(b'DATE abc\n', b'ERR syntax\n'))
    check('P112 - QUIT exact', p1(b'QUIT\n', b'BYE\n'))
    check('P113 - QUIT avec argument', p1(b'QUIT x\nQUIT\n', b'ERR syntax\nBYE\n'))
    check('P114 - ligne vide', p1(b'\nQUIT\n', b'ERR syntax\nBYE\n'))
    check('P115 - commandes groupees', p1(b'UPPER bonjour\nLEN abc\nQUIT\n', b'OK BONJOUR\nOK 3\nBYE\n'))
    check('P116 - commande fractionnee', lambda: expect(exchange(port, [b'UPPE', b'R bonjour\nLEN a', b'bc\nQUIT\n'], .04), b'OK BONJOUR\nOK 3\nBYE\n'))
    check('P117 - limite 255 octets', p1(b'LEN '+b'a'*251+b'\nQUIT\n', b'OK 251\nBYE\n'))
    check('P118 - longueur excessive et resynchronisation', p1(b'UPPER '+b'a'*600+b'\nLEN abc\nQUIT\n', b'ERR too_long\nOK 3\nBYE\n'))
    check('P119 - CR interdit et resynchronisation', p1(b'LEN a\r\nLEN abc\nQUIT\n', b'ERR invalid\nOK 3\nBYE\n'))
    check('P120 - NUL interdit et resynchronisation', p1(b'LEN a\0b\nQUIT\n', b'ERR invalid\nBYE\n'))
    check('P121 - UTF-8 hors ASCII', p1(b'LEN \xc3\xa9\nQUIT\n', b'ERR invalid\nBYE\n'))
    check('P122 - ligne trop longue ET invalide', p1(b'X\0'+b'a'*260+b'\nQUIT\n', b'ERR too_long\nBYE\n'))
    check('P123 - EOF avant LF', p1(b'LEN abc', b''))
    check('P124 - EOF entre commandes', p1(b'LEN abc\nUPPER de\n', b'OK 3\nOK DE\n'))
    check('P125 - apres QUIT ignorer les commandes suivantes', p1(b'QUIT\nLEN abc\n', b'BYE\n'))
    check('P126 - nouvelle session apres erreurs', p1(b'LEN abc\nQUIT\n', b'OK 3\nBYE\n'))
    check('P127 - client C, plusieurs commandes', lambda: client_ok('P1', port, b'UPPER abc\nBOGUS\nLEN abc\nQUIT\n', b'OK ABC\nERR unknown\nOK 3\nBYE\n'))
    check('P128 - client C, EOF local', lambda: client_ok('P1', port, b'LEN abc\n', b'OK 3\n'))

with server('P2') as port:
    def p2(req, expected):
        return lambda: session(port, req, expected)
    for tag, req, expected in [
        ('01 - addition', b'ADD 2 3\n', b'OK 5.000000\n'),
        ('02 - soustraction', b'SUB 4 9\n', b'OK -5.000000\n'),
        ('03 - multiplication', b'MUL 2.5 4\n', b'OK 10.000000\n'),
        ('04 - division', b'DIV 1 4\n', b'OK 0.250000\n'),
        ('05 - division par zero', b'DIV 5 0\n', b'ERR div0\n'),
        ('06 - division par zero negatif', b'DIV 5 -0.0\n', b'ERR div0\n'),
        ('07 - argument non numerique', b'ADD 2 x\n', b'ERR syntax\n'),
        ('08 - argument manquant', b'ADD 2\n', b'ERR syntax\n'),
        ('09 - argument excedentaire', b'ADD 2 3 4\n', b'ERR syntax\n'),
        ('10 - espaces surnumeraires', b'ADD  2 3\n', b'ERR syntax\n'),
        ('11 - virgule', b'ADD 2,5 1\n', b'ERR syntax\n'),
        ('12 - NaN interdit', b'ADD nan 2\n', b'ERR syntax\n'),
        ('13 - inf interdit', b'MUL inf 2\n', b'ERR syntax\n'),
        ('14 - hexadecimal interdit', b'ADD 0x1p0 1\n', b'ERR syntax\n'),
        ('15 - signe et exposant', b'ADD +2.5e1 -5\n', b'OK 20.000000\n'),
        ('16 - operande hors plage', b'ADD 1e999 1\n', b'ERR range\n'),
        ('17 - resultat non fini', b'MUL 1e308 1e308\n', b'ERR range\n'),
        ('18 - operateur inconnu', b'MOD 2 3\n', b'ERR unknown\n'),
        ('19 - commande du mauvais mode', b'UPPER bonjour\n', b'ERR unknown\n'),
        ('20 - plusieurs commandes avec erreur', b'ADD 2 3\nDIV 5 0\nSUB 4 9\nQUIT\n', b'OK 5.000000\nERR div0\nOK -5.000000\nBYE\n'),
        ('21 - QUIT', b'QUIT\n', b'BYE\n'),
    ]:
        check('P2' + tag, p2(req, expected))
    check('P222 - client C P2', lambda: client_ok('P2', port, b'ADD 2 3\nDIV 5 0\nQUIT\n', b'OK 5.000000\nERR div0\nBYE\n'))

check('C01 - faux serveur, reponses fractionnees et session persistante', lambda: fake('P1', b'LEN abc\nQUIT\n', [(b'LEN abc\n', [b'O', b'K 3', b'\n']), (b'QUIT\n', [b'B', b'YE\n'])], b'OK 3\nBYE\n'))
check('C02 - faux serveur, reponse tronquee', lambda: fake('P1', b'LEN abc\n', [(b'LEN abc\n', [b'OK 3'])], b'', False))
check('C03 - faux serveur, EOF sans reponse', lambda: fake('P2', b'ADD 2 3\n', [(b'ADD 2 3\n', [])], b'', False))
check('C04 - faux serveur, reponse hors format', lambda: fake('P1', b'LEN abc\n', [(b'LEN abc\n', [b'3\n'])], b'', False))
check('C05 - faux serveur, BYE premature', lambda: fake('P1', b'LEN abc\n', [(b'LEN abc\n', [b'BYE\n'])], b'', False))
check('C06 - faux serveur, QUIT sans BYE', lambda: fake('P2', b'QUIT\n', [(b'QUIT\n', [b'OK 0\n'])], b'', False))
check('C07 - faux serveur, donnees apres BYE', lambda: fake('P1', b'QUIT\n', [(b'QUIT\n', [b'BYE\nOK 3\n'])], b'BYE\n', False))
check('C08 - faux serveur, reponse trop longue', lambda: fake('P1', b'LEN abc\n', [(b'LEN abc\n', [b'OK '+b'a'*600+b'\n'])], b'', False))
print(f'Bilan : {PASS} reussis, {FAIL} echecs.')
sys.exit(1 if FAIL else 0)
