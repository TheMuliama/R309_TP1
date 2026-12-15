#!/usr/bin/env python3
"""Tests de conformite TP2. Aucun acces reseau externe ; donnees temporaires.
Le canevas du TP1 echoue a certains tests : c'est normal avant modification.
Les tests ne prouvent pas l'absence de tout defaut (par ex. envois partiels).
"""
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLIENT = ROOT / "client"
SERVER = ROOT / "serveur"
MAX = 1048576
MOIS = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()
passed = failed = 0


def verifier(nom, test):
    global passed, failed
    try:
        test()
    except (AssertionError, OSError, subprocess.SubprocessError, RuntimeError) as e:
        failed += 1
        print(f"ECHEC {nom}: {e}", flush=True)
    else:
        passed += 1
        print(f"OK    {nom}", flush=True)


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def dialogue(port, requete, fragments=False):
    with socket.create_connection(("127.0.0.1", port), timeout=4) as s:
        if fragments:
            s.sendall(requete[:2])
            s.settimeout(0.15)
            try:
                premature = s.recv(1)
            except socket.timeout:
                pass
            else:
                raise AssertionError(f"reponse avant LF: {premature!r}")
            s.settimeout(4)
            s.sendall(requete[2:])
        else:
            s.sendall(requete)
        # Demie-fermeture : plus de requetes, lecture encore possible.
        s.shutdown(socket.SHUT_WR)
        morceaux = []
        while True:
            b = s.recv(65536)
            if not b:
                return b"".join(morceaux)
            morceaux.append(b)
            if sum(map(len, morceaux)) > MAX + 1024:
                raise AssertionError("reponse trop longue")


def attendu(data):
    return f"OK {len(data)}\n".encode("ascii") + data


def brut(port, req, reponse, fragments=False):
    rep = dialogue(port, req, fragments)
    assert rep == reponse, (f"attendu {reponse[:50]!r} ({len(reponse)} octets), "
                            f"recu {rep[:50]!r} ({len(rep)} octets)")


def client(port, nom, bloc="256", sortie=subprocess.PIPE):
    return subprocess.run([str(CLIENT), "127.0.0.1", str(port), nom, bloc],
                          stdout=sortie, stderr=subprocess.PIPE, timeout=6)


def transfert(port, nom, data, bloc="256"):
    r = client(port, nom, bloc)
    assert r.returncode == 0, r.stderr[-200:].decode(errors="replace")
    assert r.stdout == data, "corps different du fichier"


def erreur_client(port, nom):
    r = client(port, nom)
    assert r.returncode != 0 and r.stdout == b"", "erreur applicative mal geree"


def serveur_fictif(reponse, succes, corps=b"", sortie_defectueuse=False):
    # Un serveur independant du C a tester, pour ne pas valider deux
    # implementations qui auraient le meme defaut de protocole.
    with socket.socket() as ls:
        ls.bind(("127.0.0.1", 0))
        ls.listen(1)
        ls.settimeout(5)
        port = ls.getsockname()[1]
        erreurs = []

        def travail():
            try:
                with ls.accept()[0] as s:
                    s.settimeout(4)
                    req = b""
                    while not req.endswith(b"\n"):
                        b = s.recv(1)
                        if not b or len(req) >= 64:
                            raise AssertionError("requete client invalide")
                        req += b
                    assert req == b"mars\n", f"requete recue: {req!r}"
                    # Envoi en morceaux, sans imposer leur decoupage en segments.
                    try:
                        for b in reponse:
                            s.sendall(bytes([b]))
                    except (BrokenPipeError, ConnectionResetError):
                        if succes:
                            raise
            except (OSError, AssertionError) as e:
                erreurs.append(str(e))

        t = threading.Thread(target=travail, daemon=True)
        t.start()
        if sortie_defectueuse:
            with open("/dev/full", "wb") as f:
                r = client(port, "mars", "2", f)
        else:
            r = client(port, "mars", "2")
        t.join(6)
        assert not t.is_alive(), "serveur fictif bloque"
        assert not erreurs, erreurs
        assert (r.returncode == 0) == succes, (f"retour {r.returncode}, "
                                                 f"stderr={r.stderr[-200:]!r}")
        if succes:
            assert r.stdout == corps, "corps incorrect"


def main():
    if not CLIENT.is_file() or not SERVER.is_file():
        raise SystemExit("Executer make avant le test.")
    with tempfile.TemporaryDirectory(prefix="r309-tp2-") as temp:
        dossier = Path(temp)
        shutil.copytree(ROOT / "mois", dossier / "mois")
        p = dossier / "mois"
        port = port_libre()
        with (dossier / "serveur.log").open("wb") as journal:
            proc = subprocess.Popen([str(SERVER), str(port)], cwd=dossier,
                                    stdout=journal, stderr=journal)
            try:
                # Une connexion vide de verification est licite.
                for _ in range(60):
                    if proc.poll() is not None:
                        raise RuntimeError("serveur arrete au demarrage")
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                            break
                    except OSError:
                        time.sleep(0.05)
                else:
                    raise RuntimeError("serveur non disponible")
                for nom in MOIS:
                    data = (p / nom).read_bytes()
                    verifier(f"serveur {nom}", lambda n=nom,d=data:
                             brut(port, (n+"\n").encode(), attendu(d)))
                verifier("client mars bloc 1", lambda: transfert(port,"mars",b"31\n","1"))
                verifier("client avril UTF-8", lambda: transfert(port,"avril",(p/"avril").read_bytes(),"2"))
                verifier("nom inconnu", lambda: brut(port,b"pluie\n",b"ERR unknown\n"))
                verifier("client erreur applicative", lambda: erreur_client(port,"pluie"))
                verifier("nom invalide chemin", lambda: brut(port,b"../mars\n",b"ERR invalid\n"))
                verifier("nom vide", lambda: brut(port,b"\n",b"ERR invalid\n"))
                verifier("nom de 33 lettres", lambda: brut(port,b"a"*33+b"\n",b"ERR invalid\n"))
                verifier("requete fractionnee", lambda: brut(port,b"mars\n",attendu(b"31\n"),True))
                fichier = p / "mai"
                fichier.unlink()
                verifier("fichier absent", lambda: brut(port,b"mai\n",b"ERR missing\n"))
                fichier.write_bytes(b"")
                verifier("fichier vide serveur", lambda: brut(port,b"mai\n",b"OK 0\n"))
                verifier("fichier vide client", lambda: transfert(port,"mai",b""))
                data = bytes(range(256))*8 + b"X"  # 2049 octets, NUL inclus.
                fichier.write_bytes(data)
                verifier("binaire serveur", lambda: brut(port,b"mai\n",attendu(data)))
                verifier("binaire client", lambda: transfert(port,"mai",data))
                data = b"x" * MAX
                fichier.write_bytes(data)
                verifier("taille maximale", lambda: brut(port,b"mai\n",attendu(data)))
                verifier("client taille maximale", lambda: transfert(port,"mai",data))
                fichier.write_bytes(data+b"x")
                verifier("taille excessive", lambda: brut(port,b"mai\n",b"ERR too_large\n"))
                fichier.unlink()
                fichier.mkdir()
                verifier("repertoire refuse", lambda: brut(port,b"mai\n",b"ERR io\n"))
                fichier.rmdir()
                fichier.symlink_to("mars")
                verifier("lien symbolique refuse", lambda: brut(port,b"mai\n",b"ERR io\n"))
                fichier.unlink()
                os.mkfifo(fichier)
                verifier("tube nomme refuse", lambda: brut(port,b"mai\n",b"ERR io\n"))
                verifier("serveur encore disponible", lambda: brut(port,b"mars\n",attendu(b"31\n")))
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    verifier("client reponse fractionnee", lambda: serveur_fictif(b"OK 3\n31\n", True, b"31\n"))
    verifier("client EOF premature", lambda: serveur_fictif(b"OK 3\n3", False))
    verifier("client octets excedentaires", lambda: serveur_fictif(b"OK 3\n31\nX", False))
    verifier("client en-tete invalide", lambda: serveur_fictif(b"OK -1\n", False))
    verifier("client en-tete trop grand", lambda: serveur_fictif(b"OK 1048577\n", False))
    verifier("client en-tete incomplet", lambda: serveur_fictif(b"OK 3", False))
    verifier("client erreur stdout", lambda: serveur_fictif(b"OK 3\n31\n", False, sortie_defectueuse=True))
    print(f"\nBilan : {passed} reussis, {failed} echecs.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
