#!/usr/bin/env python3
"""
TomSSH 1.3.0 - Client SSH / Telnet / Raw / Série façon PuTTY, 100 % Python.

Bibliothèques (toutes en pur Python) :
    paramiko  -> protocole SSH
    pyte      -> émulation de terminal (couleurs, vim, htop...)
    pyserial  -> port série
    tkinter   -> interface graphique (fourni avec Python)

Le programme propose d'installer paramiko, pyte et pyserial tout seul s'ils manquent.
Lancer :  double-clic sur tomssh.pyw (sans fenêtre CMD)
"""

import base64
import os
import platform
import codecs
import hashlib
import json
import queue
import re
import select
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

APP_NAME = "TomSSH"
APP_VERSION = "1.3.0"
IS_MAC = sys.platform == "darwin"

# ---- informations affichées dans Aide > À propos
COMMUNITY_NAME = "r/HardwareReseau"
COMMUNITY_URL = "https://www.reddit.com/r/HardwareReseau/"
GITHUB_USER = "ccvb2000"
GITHUB_URL = "https://github.com/ccvb2000"
WEBSITE_URL = "https://ccvb2000.github.io/mon-site-web-TomSSH/"

# ---- mises à jour : dernière "release" publiée sur GitHub
UPDATE_API = f"https://api.github.com/repos/{GITHUB_USER}/TomSSH/releases/latest"
RELEASES_URL = f"https://github.com/{GITHUB_USER}/TomSSH/releases/latest"
DOWNLOAD_PREFIX = f"https://github.com/{GITHUB_USER}/TomSSH/releases/download/"

# icône : logo1.ico à côté de ce fichier (sinon la copie intégrée LOGO_PNG est utilisée)
APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
HOME = Path.home()
CONFIG_FILE = HOME / ".tomssh_config.json"
KNOWN_HOSTS = HOME / ".tomssh_known_hosts"
LOG_FILE = HOME / "tomssh_error.log"

# reprend les sessions et clés d'hôte de l'ancien nom (PySSH Pro)
for _new, _old in ((CONFIG_FILE, ".pyssh_config.json"), (KNOWN_HOSTS, ".pyssh_known_hosts")):
    try:
        if not _new.exists() and (HOME / _old).exists():
            _new.write_bytes((HOME / _old).read_bytes())
    except OSError:
        pass

# logo1.ico converti en PNG
LOGO_PNG = (
    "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"
    "8v8iQEjGoDlLlgAAAABJRU5ErkJggg=="
)

paramiko = None   # chargés par load_deps()
pyte = None
TermScreen = None
serial = None

PAD = 6

DEFAULT_PORTS = {"SSH": 22, "Telnet": 23, "Raw": 0, "Série": 0}

DEFAULTS = {
    "name": "", "protocol": "SSH", "host": "", "port": 22, "user": "",
    "password": "", "keyfile": "", "passphrase": "", "use_agent": True,
    "compression": False, "keepalive": 30, "timeout": 15, "term": "xterm-256color",
    "font": "Courier", "size": 13 if IS_MAC else 11, "theme": "Classique (noir)",
    "fg": "#d0d0d0", "bg": "#000000", "cursor": "#00ff66",
    "scrollback": 5000, "copy_on_select": True, "tunnels": [],
    "serial_port": "", "baud": 9600, "databits": "8", "parity": "Aucune",
    "stopbits": "1", "flow": "Aucun",
}

THEMES = {
    "Classique (noir)":       ("#d0d0d0", "#000000", "#00ff66"),
    "PuTTY":                  ("#bbbbbb", "#000000", "#00ff00"),
    "Vert sur noir":          ("#33ff33", "#000000", "#33ff33"),
    "Solarized sombre":       ("#93a1a1", "#002b36", "#b58900"),
    "Dracula":                ("#f8f8f2", "#282a36", "#ff79c6"),
    "Monokai":                ("#f8f8f2", "#272822", "#f8f8f0"),
    "Clair":                  ("#1e1e1e", "#fafafa", "#0066cc"),
}

ANSI = {
    "black": "#2e3436", "red": "#cc0000", "green": "#4e9a06", "brown": "#c4a000",
    "blue": "#3465a4", "magenta": "#75507b", "cyan": "#06989a", "white": "#d3d7cf",
    "brightblack": "#555753", "brightred": "#ef2929", "brightgreen": "#8ae234",
    "brightbrown": "#fce94f", "brightblue": "#729fcf", "brightmagenta": "#ad7fa8",
    "brightcyan": "#34e2e2", "brightwhite": "#eeeeee",
}

MODIFIER_KEYS = {"Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
                 "Caps_Lock", "Meta_L", "Meta_R", "Num_Lock", "Super_L", "Super_R",
                 "ISO_Level3_Shift", "Mode_switch", "Option_L", "Option_R"}
ARROWS = {"Up": "A", "Down": "B", "Right": "C", "Left": "D"}
FKEYS = {"F1": "\x1bOP", "F2": "\x1bOQ", "F3": "\x1bOR", "F4": "\x1bOS",
         "F5": "\x1b[15~", "F6": "\x1b[17~", "F7": "\x1b[18~", "F8": "\x1b[19~",
         "F9": "\x1b[20~", "F10": "\x1b[21~", "F11": "\x1b[23~", "F12": "\x1b[24~"}
SPECIAL = {"BackSpace": "\x7f", "Tab": "\t", "ISO_Left_Tab": "\x1b[Z", "Return": "\r",
           "KP_Enter": "\r", "Escape": "\x1b", "Delete": "\x1b[3~", "Insert": "\x1b[2~",
           "Prior": "\x1b[5~", "Next": "\x1b[6~"}


# =========================================================== utilitaires
def sanitize(cfg):
    """Copie sans mots de passe (jamais écrits sur le disque)."""
    c = dict(cfg)
    c["password"] = ""
    c["passphrase"] = ""
    return c


def load_deps(root):
    """Importe paramiko et pyte ; propose de les installer s'ils manquent."""
    global paramiko, pyte, serial
    missing = []
    for mod, package in (("paramiko", "paramiko"), ("pyte", "pyte"), ("serial", "pyserial")):
        try:
            __import__(mod)
        except ImportError:
            missing.append(package)
    if missing and getattr(sys, "frozen", False):
        # dans le .exe, pas de pip : sys.executable est TomSSH lui-même
        messagebox.showerror(APP_NAME, "Installation incomplète, réinstallez TomSSH.\n"
                             "Module manquant : " + ", ".join(missing), parent=root)
        return False
    if missing:
        ok = messagebox.askyesno(
            APP_NAME,
            "Il manque : " + ", ".join(missing) + ".\n\nVoulez-vous les installer maintenant ?",
            parent=root)
        if not ok:
            return False
        win = tk.Toplevel(root)
        win.title("Installation")
        ttk.Label(win, text="Installation en cours…\nMerci de patienter.", padding=30).pack()
        win.update()
        res = subprocess.run([sys.executable, "-m", "pip", "install", *missing],
                             capture_output=True, text=True,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        win.destroy()
        if res.returncode != 0:
            messagebox.showerror(
                APP_NAME,
                "L'installation a échoué.\nEssayez dans un terminal :\n\n"
                f"{sys.executable} -m pip install {' '.join(missing)}\n\n{res.stderr[-500:]}")
            return False
        import importlib
        importlib.invalidate_caches()
    import paramiko as _p
    import pyte as _t
    import serial as _s
    import serial.tools.list_ports
    paramiko, pyte, serial = _p, _t, _s
    _make_screen_class()
    return True


def _make_screen_class():
    global TermScreen

    class _TermScreen(pyte.HistoryScreen):
        """Écran pyte avec historique ; répond aux requêtes du serveur."""

        def __init__(self, cols, rows, history, send):
            super().__init__(cols, rows, history=history)
            self._send = send

        def write_process_input(self, data):
            try:
                self._send(data.encode("utf-8"))
            except Exception:
                pass

    TermScreen = _TermScreen


_fixed_cache = None


def fixed_fonts():
    global _fixed_cache
    if _fixed_cache is None:
        out = []
        for fam in sorted(set(tkfont.families())):
            if fam.startswith("@"):
                continue
            try:
                if tkfont.Font(family=fam, size=10).metrics("fixed"):
                    out.append(fam)
            except tk.TclError:
                pass
        _fixed_cache = out or ["Courier"]
    return _fixed_cache


def default_font():
    fams = set(fixed_fonts())
    for f in ("Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono",
              "Liberation Mono", "Courier New", "Courier"):
        if f in fams:
            return f
    return next(iter(fams))


def serial_ports():
    """Ports série détectés : les adaptateurs USB (câbles console) en premier."""
    try:
        ports = serial.tools.list_ports.comports()
    except Exception:
        return []
    ports = [p for p in ports if p.vid is not None or p.hwid != "n/a"]
    return [p.device for p in sorted(ports, key=lambda p: (p.vid is None, p.device))]


def default_serial_port():
    ports = serial_ports()
    if ports:
        return ports[0]
    if sys.platform.startswith("win"):
        return "COM1"
    return "/dev/cu.usbserial" if sys.platform == "darwin" else "/dev/ttyUSB0"


def recvn(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("fermé")
        buf += chunk
    return buf


def pipe(a, b):
    """Relaie les données entre deux objets socket/canal jusqu'à fermeture."""
    try:
        while True:
            r, _, _ = select.select([a, b], [], [], 1.0)
            if a in r:
                d = a.recv(8192)
                if not d:
                    break
                b.sendall(d)
            if b in r:
                d = b.recv(8192)
                if not d:
                    break
                a.sendall(d)
    except Exception:
        pass
    finally:
        for x in (a, b):
            try:
                x.close()
            except Exception:
                pass


def socks5_handle(sock, transport):
    """Mini serveur SOCKS5 (tunnel dynamique, comme ssh -D)."""
    try:
        recvn(sock, 1)
        n = recvn(sock, 1)[0]
        recvn(sock, n)
        sock.sendall(b"\x05\x00")
        _, cmd, _, atyp = recvn(sock, 4)
        if cmd != 1:
            sock.sendall(b"\x05\x07\x00\x01" + b"\0" * 6)
            return
        if atyp == 1:
            host = socket.inet_ntoa(recvn(sock, 4))
        elif atyp == 3:
            host = recvn(sock, recvn(sock, 1)[0]).decode()
        elif atyp == 4:
            host = socket.inet_ntop(socket.AF_INET6, recvn(sock, 16))
        else:
            return
        port = struct.unpack(">H", recvn(sock, 2))[0]
        try:
            chan = transport.open_channel("direct-tcpip", (host, port), sock.getpeername())
        except Exception:
            sock.sendall(b"\x05\x05\x00\x01" + b"\0" * 6)
            return
        sock.sendall(b"\x05\x00\x00\x01" + b"\0" * 6)
        pipe(sock, chan)
    except Exception:
        pass
    finally:
        try:
            sock.close()
        except Exception:
            pass


# ========================================================== connexions
class Connection:
    """Base : tourne dans un thread, parle à l'interface via une queue."""

    def __init__(self, app, cfg, q):
        self.app, self.cfg, self.q = app, cfg, q
        self.closed = False
        self.rx = self.tx = 0       # octets reçus / envoyés
        self.lost = False           # coupure ou erreur
        self._wait = None           # question en attente dans le terminal

    def start(self, cols, rows):
        threading.Thread(target=self._main, args=(cols, rows), daemon=True).start()

    def _main(self, cols, rows):
        try:
            self.run(cols, rows)
        except Exception as exc:
            if not self.closed:
                self.lost = True
                self.q.put(("info", f"Erreur : {exc}"))
        finally:
            self.cleanup()
            self.q.put(("closed", None))

    def run(self, cols, rows):
        raise NotImplementedError

    def send(self, data):
        pass

    def resize(self, cols, rows):
        pass

    def cleanup(self):
        self.closed = True

    def close(self):
        self.cleanup()
        if self._wait:              # débloque une question restée sans réponse
            self._wait.set()

    def ask_user(self, prompt, secret=False, title=APP_NAME):
        """Sur Mac la question est posée dans le terminal : pas de fenêtre."""
        if not IS_MAC:
            return self.app.ask(prompt, secret=secret, title=title)
        ev, box = threading.Event(), []
        self._wait = ev
        self.q.put(("ask", (prompt, secret, ev, box)))
        if not self.closed:
            ev.wait()
        return box[0] if box else None


class CountingSocket:
    """Socket qui compte le trafic réel (terminal et tunnels compris)."""

    def __init__(self, sock, conn):
        self.sock, self.conn = sock, conn
        self.last_rx = time.monotonic()

    def recv(self, n):
        data = self.sock.recv(n)
        self.conn.rx += len(data)
        self.last_rx = time.monotonic()
        return data

    def send(self, data):
        sent = self.sock.send(data)
        self.conn.tx += sent
        return sent

    def __getattr__(self, name):
        return getattr(self.sock, name)


def make_policy(conn):
    app = conn.app
    class Policy(paramiko.MissingHostKeyPolicy):
        def missing_host_key(self, client, hostname, key):
            fp = "SHA256:" + base64.b64encode(
                hashlib.sha256(key.asbytes()).digest()).decode().rstrip("=")
            if IS_MAC:
                rep = conn.ask_user(
                    f"Serveur {hostname} inconnu.\r\nEmpreinte : {fp}\r\n"
                    "Faire confiance ? o = oui et mémoriser, n = cette fois, a = abandonner :")
                ans = {"o": True, "n": False}.get((rep or "").strip().lower())
            else:
                ans = app.ask_main(lambda: messagebox.askyesnocancel(
                "Clé d'hôte inconnue",
                f"Le serveur {hostname} n'est pas encore connu.\n\n"
                f"Type de clé : {key.get_name()}\nEmpreinte : {fp}\n\n"
                "Oui = faire confiance et mémoriser\n"
                "Non = se connecter cette fois seulement\n"
                "Annuler = abandonner", parent=app.root))
            if ans is None:
                raise paramiko.SSHException("Clé d'hôte refusée par l'utilisateur")
            if ans:
                client.get_host_keys().add(hostname, key.get_name(), key)
                try:
                    client.save_host_keys(str(KNOWN_HOSTS))
                except Exception:
                    pass
    return Policy()


class SSHConnection(Connection):
    def __init__(self, *a):
        super().__init__(*a)
        self.client = None
        self.chan = None
        self.listeners = []

    def run(self, cols, rows):
        cfg = self.cfg
        host, port = cfg["host"].strip(), int(cfg["port"])
        user = cfg["user"].strip() or self.ask_user(f"Identifiant pour {host} :",
                                                    title="Connexion SSH")
        if not user:
            raise RuntimeError("Connexion annulée")
        password = cfg.get("password") or None
        keyfile = cfg.get("keyfile") or None
        passphrase = cfg.get("passphrase") or None
        self.q.put(("info", f"Connexion à {user}@{host}:{port} …"))

        for attempt in range(3):
            client = paramiko.SSHClient()
            if KNOWN_HOSTS.exists():
                client.load_host_keys(str(KNOWN_HOSTS))
            client.load_system_host_keys()
            client.set_missing_host_key_policy(make_policy(self))
            try:
                sock = CountingSocket(
                    socket.create_connection((host, port), timeout=float(cfg["timeout"])), self)
                self.q.put(("info", "Serveur joint, authentification …"))
                client.connect(
                    host, sock=sock, port=port, username=user, password=password,
                    key_filename=keyfile, passphrase=passphrase,
                    timeout=float(cfg["timeout"]), banner_timeout=30,
                    allow_agent=bool(cfg["use_agent"]),
                    look_for_keys=not (password or keyfile),
                    compress=bool(cfg["compression"]))
                break
            except paramiko.PasswordRequiredException:
                client.close()
                passphrase = self.ask_user(f"Phrase secrète de la clé {keyfile} :", secret=True)
                if passphrase is None:
                    raise RuntimeError("Connexion annulée")
            except (paramiko.AuthenticationException, paramiko.SSHException) as exc:
                client.close()
                no_method = "No authentication methods available" in str(exc)
                if not isinstance(exc, paramiko.AuthenticationException) and not no_method:
                    raise                      # autre erreur SSH (clé d'hôte refusée, etc.)
                if attempt == 2:
                    raise RuntimeError("Authentification refusée")
                password = self.ask_user(f"Mot de passe pour {user}@{host} :", secret=True)
                if password is None:
                    raise RuntimeError("Connexion annulée")
            except Exception:
                client.close()
                raise
        else:
            raise RuntimeError("Authentification échouée")

        self.client = client
        transport = client.get_transport()
        if int(cfg["keepalive"]) > 0:
            transport.set_keepalive(int(cfg["keepalive"]))
        self.chan = client.invoke_shell(term=cfg["term"], width=cols, height=rows)
        self.q.put(("connected", None))
        self._start_tunnels(transport)
        threading.Thread(target=self._watchdog, args=(transport, sock), daemon=True).start()

        while not self.closed:
            data = self.chan.recv(65536)
            if not data:
                break
            self.q.put(("data", data))
        # fin sans "exit" du serveur = coupure
        if not self.closed and not self.chan.exit_status_ready():
            self.lost = True

    def _watchdog(self, transport, sock):
        """Détecte un câble débranché ou un serveur planté (environ 20 s)."""
        ping, replied = None, False
        while not self.closed and transport.is_active():
            time.sleep(1)
            idle = time.monotonic() - sock.last_rx
            if ping and not ping.is_alive():
                ping, replied = None, True
            if idle > 5 and ping is None:
                ping = threading.Thread(target=transport.global_request,
                                        args=("keepalive@openssh.com",), daemon=True)
                ping.start()
            # seulement si ce serveur a déjà répondu à un test
            if idle > 20 and replied and not self.closed and transport.is_active():
                self.lost = True
                self.q.put(("info", "Connexion perdue : le serveur ne répond plus"))
                try:
                    sock.sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                transport.close()
                return

    # -- tunnels --------------------------------------------------------
    def _start_tunnels(self, transport):
        for t in self.cfg.get("tunnels", []):
            try:
                kind, sport = t["type"], int(t["src_port"])
                if kind in ("L", "D"):
                    dhost, dport = None, None
                    if kind == "L":
                        dhost, dport = t["dest"].rsplit(":", 1)
                        dport = int(dport)
                    self._listen(transport, kind, sport, dhost, dport)
                    what = "dynamique (SOCKS5)" if kind == "D" else f"local -> {t['dest']}"
                    self.q.put(("info", f"Tunnel {what} sur 127.0.0.1:{sport}"))
                elif kind == "R":
                    dhost, dport = t["dest"].rsplit(":", 1)
                    dport = int(dport)

                    def handler(chan, origin, server, dh=dhost, dp=dport):
                        try:
                            s = socket.create_connection((dh, dp), timeout=10)
                        except Exception:
                            chan.close()
                            return
                        s.settimeout(None)
                        threading.Thread(target=pipe, args=(s, chan), daemon=True).start()
                    transport.request_port_forward("", sport, handler)
                    self.q.put(("info", f"Tunnel distant {sport} -> {t['dest']}"))
            except Exception as exc:
                self.q.put(("info", f"Tunnel {t} impossible : {exc}"))

    def _listen(self, transport, kind, lport, dhost, dport):
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", lport))
        srv.listen(50)
        self.listeners.append(srv)

        def serve():
            while not self.closed:
                try:
                    s, addr = srv.accept()
                except OSError:
                    break
                if kind == "D":
                    threading.Thread(target=socks5_handle, args=(s, transport),
                                     daemon=True).start()
                else:
                    threading.Thread(target=self._local_work,
                                     args=(transport, s, addr, dhost, dport), daemon=True).start()
        threading.Thread(target=serve, daemon=True).start()

    @staticmethod
    def _local_work(transport, s, addr, dhost, dport):
        try:
            ch = transport.open_channel("direct-tcpip", (dhost, dport), addr)
        except Exception:
            s.close()
            return
        pipe(s, ch)

    # -- E/S ------------------------------------------------------------
    def send(self, data):
        try:
            if self.chan:
                self.chan.sendall(data)
        except Exception:
            pass

    def resize(self, cols, rows):
        try:
            if self.chan:
                self.chan.resize_pty(width=cols, height=rows)
        except Exception:
            pass

    def cleanup(self):
        self.closed = True
        for s in self.listeners:
            try:
                s.close()
            except Exception:
                pass
        for obj in (self.chan, self.client):
            try:
                if obj:
                    obj.close()
            except Exception:
                pass


class SocketConnection(Connection):
    """Telnet (avec négociation minimale) et Raw TCP."""
    telnet = False

    def __init__(self, *a):
        super().__init__(*a)
        self.sock = None
        self._tbuf = b""

    def run(self, cols, rows):
        host, port = self.cfg["host"].strip(), int(self.cfg["port"])
        self.q.put(("info", f"Connexion à {host}:{port} ({self.cfg['protocol']}) …"))
        self.sock = socket.create_connection((host, port), timeout=float(self.cfg["timeout"]))
        self.sock.settimeout(None)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        if hasattr(socket, "SIO_KEEPALIVE_VALS"):       # Windows : test après 10 s
            self.sock.ioctl(socket.SIO_KEEPALIVE_VALS, (1, 10000, 2000))
        self.q.put(("connected", None))
        while not self.closed:
            data = self.sock.recv(65536)
            if not data:
                break
            self.rx += len(data)
            if self.telnet:
                data = self._telnet_filter(data)
            if data:
                self.q.put(("data", data))

    def _telnet_filter(self, data):
        IAC, WILL, WONT, DO, DONT, SB, SE = 255, 251, 252, 253, 254, 250, 240
        buf, self._tbuf = self._tbuf + data, b""
        out, i = bytearray(), 0
        while i < len(buf):
            b = buf[i]
            if b != IAC:
                out.append(b)
                i += 1
                continue
            if i + 1 >= len(buf):
                self._tbuf = buf[i:]
                break
            c = buf[i + 1]
            if c == IAC:
                out.append(IAC)
                i += 2
            elif c in (WILL, WONT, DO, DONT):
                if i + 2 >= len(buf):
                    self._tbuf = buf[i:]
                    break
                opt = buf[i + 2]
                reply = None
                if c == WILL:
                    reply = DO if opt in (1, 3) else DONT     # echo, go-ahead
                elif c == DO:
                    reply = WONT
                if reply:
                    try:
                        self.sock.sendall(bytes([IAC, reply, opt]))
                    except Exception:
                        pass
                i += 3
            elif c == SB:
                end = buf.find(bytes([IAC, SE]), i)
                if end < 0:
                    self._tbuf = buf[i:]
                    break
                i = end + 2
            else:
                i += 2
        return bytes(out)

    def send(self, data):
        try:
            if self.telnet:
                data = data.replace(b"\xff", b"\xff\xff").replace(b"\r", b"\r\n")
            elif b"\r" in data:
                data = data.replace(b"\r", b"\r\n")
            self.sock.sendall(data)
            self.tx += len(data)
        except Exception:
            pass

    def cleanup(self):
        self.closed = True
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass


class TelnetConnection(SocketConnection):
    telnet = True


class RawConnection(SocketConnection):
    telnet = False


class SerialConnection(Connection):
    """Port série (console de switch, routeur, Arduino...)."""

    def __init__(self, *a):
        super().__init__(*a)
        self.ser = None

    def run(self, cols, rows):
        c = self.cfg
        port, baud = c["serial_port"], int(c["baud"])
        self.q.put(("info", f"Ouverture de {port} à {baud} bauds …"))
        try:
            self.ser = serial.Serial(
                port, baud, bytesize=int(c["databits"]),
                parity={"Aucune": "N", "Paire": "E", "Impaire": "O"}[c["parity"]],
                stopbits=float(c["stopbits"]), timeout=0.1, write_timeout=2,
                xonxoff=c["flow"] == "XON/XOFF", rtscts=c["flow"] == "RTS/CTS")
        except (serial.SerialException, ValueError) as exc:
            hint = ""
            if sys.platform.startswith("linux") and "Permission" in str(exc):
                hint = " (ajoutez-vous au groupe dialout ou uucp, puis reconnectez-vous)"
            raise RuntimeError(f"Impossible d'ouvrir {port} : {exc}{hint}")
        if self.closed:
            return
        self.q.put(("connected", None))
        while not self.closed:
            data = self.ser.read(self.ser.in_waiting or 1)
            if data:
                self.rx += len(data)
                self.q.put(("data", data))

    def send(self, data):
        try:
            if self.ser:
                self.tx += self.ser.write(data) or 0
        except Exception:
            pass

    def cleanup(self):
        self.closed = True
        try:
            if self.ser:
                self.ser.close()
        except Exception:
            pass


CONNECTIONS = {"SSH": SSHConnection, "Telnet": TelnetConnection, "Raw": RawConnection,
               "Série": SerialConnection}


# =============================================================== terminal
class TerminalTab(ttk.Frame):
    def __init__(self, app, parent, cfg):
        super().__init__(parent)
        self.app = app
        self.cfg = dict(cfg)
        self.q = queue.Queue()
        self.conn = None
        self.alive = True
        self.state = "init"       # init / connected / closed
        self.offset = 0
        self.dirty = True
        self._tags = {}
        self._rs_job = None
        self.reset_stats()

        self.font = tkfont.Font(family=cfg["font"], size=int(cfg["size"]))
        self.bfont = tkfont.Font(family=cfg["font"], size=int(cfg["size"]), weight="bold")

        self.text = tk.Text(self, bg=cfg["bg"], fg=cfg["fg"], font=self.font, bd=0,
                            highlightthickness=0, padx=PAD, pady=PAD, wrap="none",
                            cursor="xterm", insertwidth=0, undo=False,
                            selectbackground="#3b6ea5", selectforeground="#ffffff",
                            exportselection=False, takefocus=True)
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self._on_scrollbar)
        self.sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_configure("cursor", background=cfg["cursor"], foreground=cfg["bg"])

        self.screen = TermScreen(80, 24, int(cfg["scrollback"]), self._send_raw)
        self.stream = pyte.Stream(self.screen)
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")

        t = self.text
        t.bind("<Key>", self._on_key)
        t.bind("<Button-1>", lambda e: t.focus_set())
        t.bind("<ButtonRelease-1>", self._on_release)
        t.bind("<Button-2>", lambda e: (self.paste(), "break")[1])
        t.bind("<Button-3>", lambda e: (self.paste(), "break")[1])
        if IS_MAC:      # Ctrl+clic = clic droit sur un trackpad
            t.bind("<Control-Button-1>", lambda e: (self.paste(), "break")[1])
        t.bind("<Configure>", self._on_configure)
        t.bind("<MouseWheel>", self._on_wheel)
        t.bind("<Button-4>", lambda e: self._on_wheel(e, 1))
        t.bind("<Button-5>", lambda e: self._on_wheel(e, -1))
        t.bind("<<Paste>>", lambda e: "break")
        t.bind("<<Cut>>", lambda e: "break")

        self.after(25, self._poll)

    # ------------------------------------------------------- cycle de vie
    def title(self):
        c = self.cfg
        if c.get("name"):
            return c["name"]
        if c["protocol"] == "Série":
            return c["serial_port"]
        who = (c["user"] + "@") if c.get("user") else ""
        return f"{who}{c['host']}"

    def reset_stats(self):
        self.t0 = self.t1 = None            # début / fin de session
        self.last = (time.monotonic(), 0, 0)
        self.down = self.up = self.peak = 0.0

    def update_stats(self):
        now, rx, tx = time.monotonic(), getattr(self.conn, "rx", 0), getattr(self.conn, "tx", 0)
        dt = now - self.last[0]
        if dt >= 0.9:
            self.down, self.up = (rx - self.last[1]) / dt, (tx - self.last[2]) / dt
            self.peak = max(self.peak, self.down, self.up)
            self.last = (now, rx, tx)

    def start(self):
        self.reset_stats()
        self.prompt = None
        self.update_idletasks()
        cols, rows = self._calc_size()
        self.screen.resize(rows, cols)
        if self.cfg["protocol"] != "SSH":
            self.screen.set_mode(pyte.modes.LNM)
        self.conn = CONNECTIONS[self.cfg["protocol"]](self.app, self.cfg, self.q)
        self.state = "init"
        self.conn.start(cols, rows)
        if IS_MAC:          # rend le clavier au terminal après la fenêtre de configuration
            self.app.root.focus_force()
        self.text.focus_set()
        self.app.refresh_tab(self)

    def reconnect(self):
        if self.conn:
            self.conn.close()
        self.screen.reset()
        self.offset = 0
        self.q = queue.Queue()
        self.dirty = True
        self.start()

    def close(self):
        self.alive = False
        if self.conn:
            self.conn.close()

    # ---------------------------------------------------------------- E/S
    def _send_raw(self, data):
        if self.conn and not self.conn.closed:
            self.conn.send(data)

    def _info(self, msg):
        self.stream.feed(f"\x1b[33m[{msg}]\x1b[0m\r\n")
        self.dirty = True

    def _poll(self):
        if not self.alive:
            return
        try:
            for _ in range(300):
                kind, payload = self.q.get_nowait()
                if kind == "data":
                    try:
                        self.stream.feed(self.decoder.decode(payload))
                    except Exception:
                        pass
                    self.dirty = True
                elif kind == "ask":
                    text, secret, ev, box = payload
                    self.prompt = {"secret": secret, "ev": ev, "box": box, "value": ""}
                    self.stream.feed(text + " ")
                    self.offset = 0
                    self.dirty = True
                    self.text.focus_set()
                elif kind == "info":
                    self._info(payload)
                elif kind == "connected":
                    self.state = "connected"
                    self.t0 = time.monotonic()
                    self._info("Connecté")
                    self.app.refresh_tab(self)
                elif kind == "closed":
                    if self.state != "closed":
                        self.state = "closed"
                        self.t1 = time.monotonic()
                        self._info("Session terminée - menu Session > Reconnecter")
                        self.app.refresh_tab(self)
        except queue.Empty:
            pass
        if self.dirty:
            self.dirty = False
            self.render()
        self.after(25, self._poll)

    # ------------------------------------------------------------ affichage
    @staticmethod
    def _color(name, default):
        if name == "default":
            return default
        if name in ANSI:
            return ANSI[name]
        if re.fullmatch(r"[0-9a-fA-F]{6}", name or ""):
            return "#" + name
        return default

    def _tag_for(self, ch):
        key = (ch.fg, ch.bg, ch.bold, ch.underscore, ch.reverse, ch.strikethrough)
        name = self._tags.get(key)
        if name:
            return name
        fg = self._color(ch.fg, self.cfg["fg"])
        bg = self._color(ch.bg, self.cfg["bg"])
        if ch.reverse:
            fg, bg = bg, fg
        name = f"s{len(self._tags)}"
        self.text.tag_configure(name, foreground=fg, background=bg,
                                font=self.bfont if ch.bold else self.font,
                                underline=bool(ch.underscore), overstrike=bool(ch.strikethrough))
        self._tags[key] = name
        return name

    def render(self):
        s, t = self.screen, self.text
        rows = s.lines
        top = list(s.history.top)
        total = len(top) + rows
        self.offset = max(0, min(self.offset, len(top)))
        end = total - self.offset
        start = end - rows
        sel = t.tag_ranges("sel")

        t.delete("1.0", "end")
        cur = None
        for i in range(start, end):
            line = top[i] if i < len(top) else s.buffer[i - len(top)]
            ridx = i - start
            run, run_tag, pos = [], None, 0
            for x in range(s.columns):
                ch = line[x]
                if (self.offset == 0 and not s.cursor.hidden
                        and ridx == s.cursor.y and x == s.cursor.x):
                    cur = (ridx + 1, pos)
                tag = self._tag_for(ch)
                if tag != run_tag and run:
                    t.insert("end", "".join(run), run_tag)
                    run = []
                run_tag = tag
                run.append(ch.data)
                pos += len(ch.data)
            if run:
                t.insert("end", "".join(run), run_tag)
            if ridx < rows - 1:
                t.insert("end", "\n")
        if cur:
            t.tag_add("cursor", f"{cur[0]}.{cur[1]}", f"{cur[0]}.{cur[1]}+1c")
        t.tag_raise("cursor")
        t.tag_raise("sel")
        if sel:
            t.tag_add("sel", str(sel[0]), str(sel[1]))

        if total > 0:
            self.sb.set(start / total, end / total)

    def _calc_size(self):
        w = max(self.text.winfo_width() - 2 * PAD, 100)
        h = max(self.text.winfo_height() - 2 * PAD, 100)
        cw = max(self.font.measure("M"), 1)
        lh = max(self.font.metrics("linespace"), 1)
        return max(w // cw, 20), max(h // lh, 5)

    def _on_configure(self, _e):
        if self._rs_job:
            self.after_cancel(self._rs_job)
        self._rs_job = self.after(80, self.apply_size)

    def apply_size(self):
        cols, rows = self._calc_size()
        if (cols, rows) != (self.screen.columns, self.screen.lines):
            self.screen.resize(rows, cols)
            if self.conn:
                self.conn.resize(cols, rows)
            self.dirty = True
            self.app.refresh_tab(self)

    def set_font_size(self, size):
        size = max(6, min(40, size))
        self.cfg["size"] = size
        self.font.configure(size=size)
        self.bfont.configure(size=size)
        self.apply_size()
        self.dirty = True

    # ------------------------------------------------------------ défilement
    def _on_scrollbar(self, *args):
        total = len(self.screen.history.top) + self.screen.lines
        if args[0] == "moveto":
            end = int(float(args[1]) * total) + self.screen.lines
            self.offset = total - end
        elif args[0] == "scroll":
            n = int(args[1])
            step = n * (self.screen.lines - 1 if args[2] == "pages" else 3)
            self.offset -= step
        self.dirty = True

    def _on_wheel(self, e, direction=None):
        if direction is None:
            direction = 1 if e.delta > 0 else -1
        if e.state & 0x4:           # Ctrl + molette = zoom
            self.set_font_size(int(self.cfg["size"]) + direction)
        else:
            self.offset += 3 * direction
            self.dirty = True
        return "break"

    # ------------------------------------------------------- clavier / souris
    def _on_key(self, e):
        ks, st = e.keysym, e.state
        ctrl, shift = st & 0x4, st & 0x1
        # AltGr (@ # [ ] { } | \ ...) est vu par Windows comme Ctrl+Alt
        altgr = bool(sys.platform.startswith("win") and ctrl and st & 0x20000 and e.char)
        if altgr:
            ctrl = 0
        if ks in MODIFIER_KEYS:
            return "break"
        if IS_MAC and st & 0x8:
            return self._mac_shortcut(ks.lower())
        if self.prompt:
            return self._prompt_key(e, ctrl)
        if shift and ks in ("Prior", "Next"):
            self.offset += (self.screen.lines - 1) * (1 if ks == "Prior" else -1)
            self.dirty = True
            return "break"
        if (ctrl and shift and ks in ("C", "c")) or (ctrl and ks == "Insert"):
            self.copy()
            return "break"
        if (ctrl and shift and ks in ("V", "v")) or (shift and ks == "Insert"):
            self.paste()
            return "break"
        if ctrl and ks in ("plus", "equal", "KP_Add"):
            self.set_font_size(int(self.cfg["size"]) + 1)
            return "break"
        if ctrl and ks in ("minus", "KP_Subtract"):
            self.set_font_size(int(self.cfg["size"]) - 1)
            return "break"

        app_cur = (1 << 5) in self.screen.mode      # DECCKM (touches fléchées en mode application)
        seq = None
        if ks in ARROWS:
            if ctrl:
                seq = "\x1b[1;5" + ARROWS[ks]
            else:
                seq = ("\x1bO" if app_cur else "\x1b[") + ARROWS[ks]
        elif ks in ("Home", "End"):
            letter = "H" if ks == "Home" else "F"
            seq = ("\x1bO" if app_cur else "\x1b[") + letter
        elif ks in FKEYS:
            seq = FKEYS[ks]
        elif ks in SPECIAL:
            seq = SPECIAL[ks]
        elif e.char and not "\uf700" <= e.char <= "\uf8ff":
            seq = e.char
            alt = (st & 0x20000) if sys.platform.startswith("win") else \
                  (st & 0x8) if sys.platform.startswith("linux") else 0
            if alt and not altgr:
                seq = "\x1b" + seq
        if seq:
            self.offset = 0
            self._send_raw(seq.encode("utf-8"))
            self.dirty = True
        return "break"

    def _type_prompt(self, chars):
        p = self.prompt
        p["value"] += chars
        if not p["secret"]:         # mot de passe : rien à l'écran
            self.stream.feed(chars)
        self.offset = 0
        self.dirty = True

    def _prompt_key(self, e, ctrl):
        p, ks = self.prompt, e.keysym
        cancel = ks == "Escape" or (ctrl and ks.lower() == "c")
        if cancel or ks in ("Return", "KP_Enter"):
            if not cancel:
                p["box"].append(p["value"])
            self.prompt = None
            self.stream.feed("\r\n")
            p["ev"].set()
        elif ks == "BackSpace":
            if p["value"]:
                p["value"] = p["value"][:-1]
                if not p["secret"]:
                    self.stream.feed("\b \b")
        elif not ctrl and e.char and e.char.isprintable():
            self._type_prompt(e.char)
        self.dirty = True
        return "break"

    def _mac_shortcut(self, key):
        """Raccourcis Commande : rien n'est envoyé au serveur."""
        size = int(self.cfg["size"])
        actions = {
            "c": self.copy, "v": self.paste,
            "t": self.app.new_connection, "w": self.app.close_tab,
            "q": self.app.quit,
            "plus": lambda: self.set_font_size(size + 1),
            "equal": lambda: self.set_font_size(size + 1),
            "minus": lambda: self.set_font_size(size - 1),
        }
        if key in actions:
            actions[key]()
        return "break"

    def _on_release(self, _e):
        if self.cfg.get("copy_on_select", True) and self.text.tag_ranges("sel"):
            self.copy()

    def copy(self):
        r = self.text.tag_ranges("sel")
        if r:
            s = self.text.get(r[0], r[1])
            s = "\n".join(line.rstrip() for line in s.split("\n"))
            self.clipboard_clear()
            self.clipboard_append(s)

    def paste(self):
        try:
            data = self.clipboard_get()
        except tk.TclError:
            return
        if self.prompt:
            self._type_prompt("".join(data.splitlines()[:1]))
            return
        data = data.replace("\r\n", "\r").replace("\n", "\r")
        if (2004 << 5) in self.screen.mode:          # collage "bracketed"
            data = "\x1b[200~" + data + "\x1b[201~"
        self.offset = 0
        self._send_raw(data.encode("utf-8"))

    def clear_history(self):
        self.screen.history.top.clear()
        self.offset = 0
        self.dirty = True


# ====================================================== fenêtre de configuration
class ConfigDialog(tk.Toplevel):
    def __init__(self, app, initial):
        super().__init__(app.root)
        self.app = app
        self.result = None
        self.title(f"{APP_NAME} - Configuration")
        self.geometry("800x600")
        self.minsize(720, 540)
        self.transient(app.root)
        self.v = {}
        self.tunnels = []

        outer = ttk.Frame(self, padding=10)
        outer.pack(fill="both", expand=True)
        body = ttk.Frame(outer)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 10))
        ttk.Label(left, text="Catégorie", font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.tree = ttk.Treeview(left, show="tree", selectmode="browse", height=14)
        self.tree.column("#0", width=190)
        self.tree.pack(fill="y", expand=True)
        for iid, parent, label in (("session", "", "Session"),
                                   ("terminal", "", "Terminal / Apparence"),
                                   ("connexion", "", "Connexion"),
                                   ("ssh", "connexion", "SSH - Authentification"),
                                   ("tunnels", "connexion", "SSH - Tunnels (ports)")):
            self.tree.insert(parent, "end", iid=iid, text=label, open=True)

        self.container = ttk.Frame(body)
        self.container.pack(side="left", fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)
        self.pages = {}
        for name in ("session", "terminal", "connexion", "ssh", "tunnels"):
            f = ttk.Frame(self.container)
            f.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = f

        self._vars(initial)
        self._page_session(self.pages["session"])
        self._page_terminal(self.pages["terminal"])
        self._page_connexion(self.pages["connexion"])
        self._page_ssh(self.pages["ssh"])
        self._page_tunnels(self.pages["tunnels"])

        btns = ttk.Frame(outer)
        btns.pack(fill="x", pady=(10, 0))
        ttk.Button(btns, text="Annuler", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(btns, text="Ouvrir  ▶", command=self.on_open).pack(side="right")

        self.tree.bind("<<TreeviewSelect>>", self._on_tree)
        self.tree.selection_set("session")
        self.bind("<Return>", lambda e: self.on_open())
        self.bind("<Escape>", lambda e: self.destroy())
        self.after(50, self.grab_set)
        self.after(100, self.focus_host)

    # ---- variables
    def _vars(self, initial):
        cfg = dict(DEFAULTS)
        cfg.update(initial or {})
        # propose le port de l'ordinateur si aucun n'est mémorisé ou s'il a disparu
        found = serial_ports()
        if not cfg["serial_port"] or (found and cfg["serial_port"] not in found):
            cfg["serial_port"] = default_serial_port()
        self.v = {
            "name": tk.StringVar(value=cfg["name"]),
            **{k: tk.StringVar(value=str(cfg[k])) for k in
               ("serial_port", "baud", "databits", "parity", "stopbits", "flow")},
            "protocol": tk.StringVar(value=cfg["protocol"]),
            "host": tk.StringVar(value=cfg["host"]),
            "port": tk.StringVar(value=str(cfg["port"])),
            "user": tk.StringVar(value=cfg["user"]),
            "password": tk.StringVar(value=""),
            "keyfile": tk.StringVar(value=cfg["keyfile"]),
            "passphrase": tk.StringVar(value=""),
            "use_agent": tk.BooleanVar(value=cfg["use_agent"]),
            "compression": tk.BooleanVar(value=cfg["compression"]),
            "keepalive": tk.StringVar(value=str(cfg["keepalive"])),
            "timeout": tk.StringVar(value=str(cfg["timeout"])),
            "term": tk.StringVar(value=cfg["term"]),
            "font": tk.StringVar(value=cfg["font"]),
            "size": tk.StringVar(value=str(cfg["size"])),
            "theme": tk.StringVar(value=cfg["theme"]),
            "fg": tk.StringVar(value=cfg["fg"]),
            "bg": tk.StringVar(value=cfg["bg"]),
            "cursor": tk.StringVar(value=cfg["cursor"]),
            "scrollback": tk.StringVar(value=str(cfg["scrollback"])),
            "copy_on_select": tk.BooleanVar(value=cfg["copy_on_select"]),
        }
        self.tunnels = [dict(t) for t in cfg.get("tunnels", [])]

    def _on_tree(self, _e=None):
        sel = self.tree.selection()
        if sel:
            self.pages[sel[0]].tkraise()

    def focus_host(self):
        self.pages["session"].tkraise()
        serie = self.v["protocol"].get() == "Série"
        (self.serial_cb if serie else self.host_entry).focus_set()

    @staticmethod
    def _group(parent, title):
        g = ttk.LabelFrame(parent, text=title, padding=10)
        g.pack(fill="x", pady=(0, 10))
        return g

    # ---- page Session
    def _page_session(self, p):
        dest = self._group(p, "Destination")
        g = self.net_box = ttk.Frame(dest)
        g.pack(fill="x")
        ttk.Label(g, text="Adresse IP ou nom d'hôte").grid(row=0, column=0, sticky="w")
        ttk.Label(g, text="Port").grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.host_entry = ttk.Entry(g, textvariable=self.v["host"], width=38)
        self.host_entry.grid(row=1, column=0, sticky="we", pady=(2, 0))
        ttk.Entry(g, textvariable=self.v["port"], width=8).grid(row=1, column=1, padx=(10, 0))
        ttk.Label(g, text="ex. 192.168.1.10  ou  serveur.exemple.com",
                  foreground="#777").grid(row=2, column=0, sticky="w", pady=(2, 0))
        g.grid_columnconfigure(0, weight=1)

        g = self.serial_box = ttk.Frame(dest)
        ttk.Label(g, text="Port série").grid(row=0, column=0, sticky="w")
        ttk.Label(g, text="Vitesse (bauds)").grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.serial_cb = ttk.Combobox(g, textvariable=self.v["serial_port"], width=26,
                                      values=serial_ports())
        self.serial_cb.grid(row=1, column=0, sticky="we")
        ttk.Combobox(g, textvariable=self.v["baud"], width=9,
                     values=[1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400, 921600]
                     ).grid(row=1, column=1, padx=(10, 0))
        ttk.Button(g, text="⟳ Actualiser", command=self._refresh_ports
                   ).grid(row=1, column=2, padx=(10, 0))
        opts = ttk.Frame(g)
        opts.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))
        for i, (label, key, values) in enumerate((
                ("Bits", "databits", ["5", "6", "7", "8"]),
                ("Parité", "parity", ["Aucune", "Paire", "Impaire"]),
                ("Stop", "stopbits", ["1", "1.5", "2"]),
                ("Contrôle de flux", "flow", ["Aucun", "XON/XOFF", "RTS/CTS"]))):
            ttk.Label(opts, text=label).grid(row=0, column=2 * i, padx=(0, 4))
            ttk.Combobox(opts, textvariable=self.v[key], values=values, state="readonly",
                         width=9).grid(row=0, column=2 * i + 1, padx=(0, 10))
        g.grid_columnconfigure(0, weight=1)

        g = self._group(p, "Type de connexion")
        for i, proto in enumerate(("SSH", "Telnet", "Raw", "Série")):
            ttk.Radiobutton(g, text=proto, value=proto, variable=self.v["protocol"],
                            command=self._on_proto).grid(row=0, column=i, padx=(0, 20))
        ttk.Label(g, text="SSH = chiffré (recommandé)  •  Telnet = non chiffré  •  "
                          "Raw = TCP brut  •  Série = câble console", foreground="#777"
                  ).grid(row=1, column=0, columnspan=4, sticky="w", pady=(4, 0))

        g = self._group(p, "Sessions enregistrées")
        g.pack(fill="both", expand=True)
        top = ttk.Frame(g)
        top.pack(fill="x")
        ttk.Label(top, text="Nom").pack(side="left")
        ttk.Entry(top, textvariable=self.v["name"]).pack(side="left", fill="x",
                                                          expand=True, padx=6)
        mid = ttk.Frame(g)
        mid.pack(fill="both", expand=True, pady=6)
        self.lb = tk.Listbox(mid, height=6, exportselection=False)
        sb = ttk.Scrollbar(mid, command=self.lb.yview)
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        side = ttk.Frame(mid)
        side.pack(side="left", padx=(8, 0), anchor="n")
        ttk.Button(side, text="Charger", command=self.load_session).pack(fill="x", pady=2)
        ttk.Button(side, text="Enregistrer", command=self.save_session).pack(fill="x", pady=2)
        ttk.Button(side, text="Supprimer", command=self.delete_session).pack(fill="x", pady=2)
        self.lb.bind("<Double-Button-1>", lambda e: (self.load_session(), self.on_open()))
        self._refresh_list()
        self._show_destination()

    def _show_destination(self):
        serie = self.v["protocol"].get() == "Série"
        show, hide = (self.serial_box, self.net_box) if serie else (self.net_box, self.serial_box)
        hide.pack_forget()
        show.pack(fill="x")

    def _refresh_ports(self):
        ports = serial_ports()
        self.serial_cb.configure(values=ports)
        if ports and self.v["serial_port"].get() not in ports:
            self.v["serial_port"].set(ports[0])

    def _on_proto(self):
        proto = self.v["protocol"].get()
        self._show_destination()
        if proto == "Série":
            self._refresh_ports()
            return
        if self.v["port"].get().strip() in ("", "0", "22", "23"):
            self.v["port"].set(str(DEFAULT_PORTS[proto]) if DEFAULT_PORTS[proto] else "")

    def _refresh_list(self):
        self.lb.delete(0, "end")
        for name in sorted(self.app.config["sessions"]):
            self.lb.insert("end", name)

    def _selected_name(self):
        s = self.lb.curselection()
        return self.lb.get(s[0]) if s else None

    def load_session(self):
        name = self._selected_name()
        if not name:
            return
        cfg = dict(DEFAULTS)
        cfg.update(self.app.config["sessions"][name])
        for k, var in self.v.items():
            if k in ("password", "passphrase"):
                continue
            var.set(cfg[k] if isinstance(var, tk.BooleanVar) else str(cfg[k]))
        self.tunnels = [dict(t) for t in cfg.get("tunnels", [])]
        self._refresh_tunnels()
        self._show_destination()

    def save_session(self):
        cfg = self.collect(validate=False)
        name = cfg["name"].strip() or (
            f"{cfg['user']}@{cfg['host']}" if cfg["user"] else cfg["host"])
        if cfg["protocol"] == "Série":
            name = cfg["name"].strip() or cfg["serial_port"]
        elif not cfg["host"].strip():
            messagebox.showwarning(APP_NAME, "Entrez d'abord une adresse.", parent=self)
            return
        cfg["name"] = name
        self.v["name"].set(name)
        self.app.config["sessions"][name] = sanitize(cfg)
        self.app.save_config()
        self._refresh_list()

    def delete_session(self):
        name = self._selected_name()
        if name and messagebox.askyesno(APP_NAME, f"Supprimer « {name} » ?", parent=self):
            self.app.config["sessions"].pop(name, None)
            self.app.save_config()
            self._refresh_list()

    # ---- page Terminal
    def _page_terminal(self, p):
        g = self._group(p, "Police")
        ttk.Label(g, text="Police").grid(row=0, column=0, sticky="w")
        ttk.Label(g, text="Taille").grid(row=0, column=1, sticky="w", padx=(10, 0))
        ttk.Combobox(g, textvariable=self.v["font"], values=fixed_fonts(), width=30,
                     state="readonly").grid(row=1, column=0, sticky="we")
        ttk.Spinbox(g, from_=6, to=40, textvariable=self.v["size"], width=5
                    ).grid(row=1, column=1, padx=(10, 0))
        g.grid_columnconfigure(0, weight=1)

        g = self._group(p, "Couleurs")
        ttk.Label(g, text="Thème").grid(row=0, column=0, sticky="w", padx=6, pady=3)
        cb = ttk.Combobox(g, textvariable=self.v["theme"], values=list(THEMES), state="readonly")
        cb.grid(row=0, column=1, columnspan=2, sticky="we")
        cb.bind("<<ComboboxSelected>>", self._on_theme)
        self._color_row(g, "Texte", "fg", 1)
        self._color_row(g, "Fond", "bg", 2)
        self._color_row(g, "Curseur", "cursor", 3)

        g = self._group(p, "Comportement")
        ttk.Label(g, text="Lignes d'historique (scrollback)").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(g, from_=100, to=100000, increment=500, textvariable=self.v["scrollback"],
                    width=9).grid(row=0, column=1, padx=10)
        ttk.Checkbutton(g, text="Copier automatiquement la sélection (clic droit = coller)",
                        variable=self.v["copy_on_select"]).grid(row=1, column=0, columnspan=2,
                                                                sticky="w", pady=(6, 0))

        g = self._group(p, "Aperçu")
        self.pv_font = tkfont.Font()
        self.preview = tk.Label(
            g, justify="left", anchor="nw", padx=8, pady=8, height=4,
            text="user@serveur:~$ ls -la\ndrwxr-xr-x  5 user user 4096 déc. 12 .\n"
                 "user@serveur:~$ _")
        self.preview.pack(fill="x")
        for k in ("font", "size", "fg", "bg"):
            self.v[k].trace_add("write", lambda *a: self._preview())
        self._preview()

    def _color_row(self, parent, label, key, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=6, pady=3)
        sw = tk.Label(parent, width=8, bg=self.v[key].get(), relief="solid", bd=1)
        sw.grid(row=row, column=1, padx=6, sticky="w")

        def pick():
            c = colorchooser.askcolor(color=self.v[key].get(), parent=self)[1]
            if c:
                self.v[key].set(c)
        ttk.Button(parent, text="Choisir…", command=pick).grid(row=row, column=2, sticky="w")
        self.v[key].trace_add("write", lambda *a: sw.config(bg=self.v[key].get()))

    def _on_theme(self, _e=None):
        fg, bg, cur = THEMES[self.v["theme"].get()]
        self.v["fg"].set(fg)
        self.v["bg"].set(bg)
        self.v["cursor"].set(cur)

    def _preview(self):
        try:
            self.pv_font.configure(family=self.v["font"].get(), size=int(self.v["size"].get()))
            self.preview.configure(font=self.pv_font, fg=self.v["fg"].get(),
                                   bg=self.v["bg"].get())
        except (ValueError, tk.TclError):
            pass

    # ---- page Connexion
    def _page_connexion(self, p):
        g = self._group(p, "Identité")
        ttk.Label(g, text="Nom d'utilisateur (laisser vide = demandé à la connexion)"
                  ).grid(row=0, column=0, sticky="w")
        ttk.Entry(g, textvariable=self.v["user"], width=30).grid(row=1, column=0, sticky="w")

        g = self._group(p, "Réseau")
        ttk.Label(g, text="Délai de connexion (secondes)").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Spinbox(g, from_=1, to=120, textvariable=self.v["timeout"], width=6
                    ).grid(row=0, column=1, padx=10)
        ttk.Label(g, text="Keep-alive toutes les N secondes (0 = désactivé)"
                  ).grid(row=1, column=0, sticky="w", pady=3)
        ttk.Spinbox(g, from_=0, to=600, textvariable=self.v["keepalive"], width=6
                    ).grid(row=1, column=1, padx=10)

        g = self._group(p, "Terminal")
        ttk.Label(g, text="Type de terminal envoyé au serveur").grid(row=0, column=0, sticky="w")
        ttk.Combobox(g, textvariable=self.v["term"], width=20,
                     values=["xterm-256color", "xterm", "vt100", "linux"]
                     ).grid(row=0, column=1, padx=10)

    # ---- page SSH
    def _page_ssh(self, p):
        g = self._group(p, "Authentification")
        ttk.Label(g, text="Mot de passe (jamais enregistré)").grid(row=0, column=0, sticky="w")
        ttk.Entry(g, textvariable=self.v["password"], show="•", width=34
                  ).grid(row=1, column=0, sticky="we", columnspan=2)
        ttk.Label(g, text="Clé privée (optionnel)").grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(g, textvariable=self.v["keyfile"]).grid(row=3, column=0, sticky="we")
        ttk.Button(g, text="Parcourir…", command=self._browse_key).grid(row=3, column=1, padx=6)
        ttk.Label(g, text="Phrase secrète de la clé (jamais enregistrée)"
                  ).grid(row=4, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(g, textvariable=self.v["passphrase"], show="•"
                  ).grid(row=5, column=0, sticky="we", columnspan=2)
        g.grid_columnconfigure(0, weight=1)

        g = self._group(p, "Options")
        ttk.Checkbutton(g, text="Utiliser l'agent SSH (si disponible)",
                        variable=self.v["use_agent"]).pack(anchor="w")
        ttk.Checkbutton(g, text="Activer la compression", variable=self.v["compression"]
                        ).pack(anchor="w", pady=(4, 0))
        ttk.Label(p, text="Si aucun mot de passe n'est saisi, il vous sera demandé "
                          "à la connexion.", foreground="#777").pack(anchor="w")

    def _browse_key(self):
        path = filedialog.askopenfilename(title="Choisir une clé privée", parent=self)
        if path:
            self.v["keyfile"].set(path)

    # ---- page Tunnels
    def _page_tunnels(self, p):
        g = self._group(p, "Redirection de ports (port forwarding)")
        g.pack(fill="both", expand=True)
        self.t_kind = tk.StringVar(value="Local")
        self.t_src = tk.StringVar()
        self.t_dst = tk.StringVar()

        row = ttk.Frame(g)
        row.pack(fill="x")
        ttk.Label(row, text="Type").grid(row=0, column=0, sticky="w")
        ttk.Label(row, text="Port source").grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(row, text="Destination (hôte:port)").grid(row=0, column=2, sticky="w", padx=6)
        cb = ttk.Combobox(row, textvariable=self.t_kind, state="readonly", width=10,
                          values=["Local", "Distant", "Dynamique"])
        cb.grid(row=1, column=0)
        ttk.Entry(row, textvariable=self.t_src, width=10).grid(row=1, column=1, padx=6)
        self.t_dst_entry = ttk.Entry(row, textvariable=self.t_dst, width=28)
        self.t_dst_entry.grid(row=1, column=2, padx=6, sticky="we")
        ttk.Button(row, text="Ajouter", command=self._add_tunnel).grid(row=1, column=3, padx=6)
        row.grid_columnconfigure(2, weight=1)
        cb.bind("<<ComboboxSelected>>", self._on_tkind)

        self.ttree = ttk.Treeview(g, columns=("type", "src", "dst"), show="headings", height=8)
        for c, label, w in (("type", "Type", 90), ("src", "Port source", 100),
                            ("dst", "Destination", 260)):
            self.ttree.heading(c, text=label)
            self.ttree.column(c, width=w)
        self.ttree.pack(fill="both", expand=True, pady=8)
        ttk.Button(g, text="Supprimer la sélection", command=self._del_tunnel).pack(anchor="e")
        ttk.Label(p, text="Local : ouvre le port 127.0.0.1:<source> et l'envoie vers la "
                          "destination via le serveur.\nDistant : le serveur ouvre le port "
                          "<source> et le renvoie vers la destination (côté votre PC).\n"
                          "Dynamique : proxy SOCKS5 local sur le port <source>.",
                  foreground="#777", justify="left").pack(anchor="w")
        self._refresh_tunnels()

    LABELS = {"L": "Local", "R": "Distant", "D": "Dynamique"}

    def _on_tkind(self, _e=None):
        self.t_dst_entry.configure(state="disabled" if self.t_kind.get() == "Dynamique"
                                   else "normal")

    def _add_tunnel(self):
        kind = {"Local": "L", "Distant": "R", "Dynamique": "D"}[self.t_kind.get()]
        try:
            sport = int(self.t_src.get())
            assert 1 <= sport <= 65535
        except Exception:
            messagebox.showerror(APP_NAME, "Port source invalide.", parent=self)
            return
        dest = self.t_dst.get().strip()
        if kind != "D":
            try:
                h, pt = dest.rsplit(":", 1)
                assert h and 1 <= int(pt) <= 65535
            except Exception:
                messagebox.showerror(APP_NAME, "Destination invalide (format hôte:port).",
                                     parent=self)
                return
        self.tunnels.append({"type": kind, "src_port": sport, "dest": dest if kind != "D" else ""})
        self.t_src.set("")
        self.t_dst.set("")
        self._refresh_tunnels()

    def _del_tunnel(self):
        for iid in sorted((int(i) for i in self.ttree.selection()), reverse=True):
            del self.tunnels[iid]
        self._refresh_tunnels()

    def _refresh_tunnels(self):
        self.ttree.delete(*self.ttree.get_children())
        for i, t in enumerate(self.tunnels):
            self.ttree.insert("", "end", iid=str(i),
                              values=(self.LABELS[t["type"]], t["src_port"], t["dest"] or "SOCKS5"))

    # ---- validation / résultat
    def collect(self, validate=True):
        v = self.v
        cfg = dict(DEFAULTS)
        for k, var in v.items():
            cfg[k] = var.get()
        cfg["tunnels"] = [dict(t) for t in self.tunnels]
        cfg["host"] = cfg["host"].strip()
        cfg["serial_port"] = cfg["serial_port"].strip()
        if validate and cfg["protocol"] == "Série":
            if not cfg["serial_port"]:
                raise ValueError("Choisissez un port série.")
            if not str(cfg["baud"]).isdigit() or int(cfg["baud"]) <= 0:
                raise ValueError("La vitesse doit être un nombre positif.")
        elif validate:
            if not cfg["host"]:
                raise ValueError("Entrez une adresse IP ou un nom d'hôte.")
            try:
                cfg["port"] = int(cfg["port"])
                assert 1 <= cfg["port"] <= 65535
            except Exception:
                raise ValueError("Le port doit être un nombre entre 1 et 65535.")
        for k, default in (("size", DEFAULTS["size"]), ("scrollback", 5000), ("keepalive", 30),
                           ("timeout", 15)):
            try:
                cfg[k] = int(cfg[k])
            except (ValueError, TypeError):
                cfg[k] = default
        if cfg["timeout"] <= 0:
            cfg["timeout"] = 15
        return cfg

    def on_open(self):
        try:
            self.result = self.collect()
        except ValueError as exc:
            messagebox.showwarning(APP_NAME, str(exc), parent=self)
            self.tree.selection_set("session")
            return
        self.destroy()


# =============================================================== application
def version_tuple(text):
    """'v1.2' -> (1, 2, 0), pour comparer les numéros de version."""
    nums = [int(n) for n in re.findall(r"\d+", text)[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def https_context():
    """Certificats de certifi si présent (sinon ceux du système)."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch_latest_release():
    req = urllib.request.Request(UPDATE_API, headers={"User-Agent": APP_NAME,
                                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=10, context=https_context()) as r:
        return json.load(r)


def download_installer(asset, progress, cancel):
    """Télécharge l'installateur et vérifie sa taille et son empreinte SHA-256."""
    url = asset["browser_download_url"]
    if not url.startswith(DOWNLOAD_PREFIX):
        raise ValueError("adresse de téléchargement inattendue")
    path = Path(tempfile.mkdtemp(prefix="tomssh_maj_")) / Path(asset["name"]).name
    sha, done = hashlib.sha256(), 0
    req = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
    with urllib.request.urlopen(req, timeout=30, context=https_context()) as r, open(path, "wb") as out:
        while not cancel.is_set():
            block = r.read(65536)
            if not block:
                break
            out.write(block)
            sha.update(block)
            done += len(block)
            progress[0] = done * 100 / max(asset["size"], 1)
    if cancel.is_set():
        return None
    digest = asset.get("digest") or ""
    if done != asset["size"] or (digest.startswith("sha256:") and digest[7:] != sha.hexdigest()):
        raise ValueError("fichier incomplet ou corrompu")
    return path


def run_in_background(root, work, done, tick=None):
    """Lance work() dans un thread, puis done(résultat, erreur) dans l'interface."""
    box = queue.Queue()

    def worker():
        try:
            box.put((work(), None))
        except Exception as e:
            box.put((None, e))

    def poll():
        if tick:
            tick()
        try:
            result = box.get_nowait()
        except queue.Empty:
            root.after(100, poll)
        else:
            done(*result)

    threading.Thread(target=worker, daemon=True).start()
    root.after(100, poll)


GUIDE = (
    ("Se connecter", """1. Menu Session > Nouvelle connexion.
2. Choisissez le type : SSH (chiffré, recommandé), Telnet, Raw ou Série.
3. Entrez l'adresse IP ou le nom d'hôte, puis le port (SSH : 22, Telnet : 23).
4. Cliquez sur « Ouvrir ».
À la première connexion SSH, vérifiez l'empreinte du serveur : « Oui » la mémorise, « Non » accepte une seule fois, « Annuler » abandonne."""),
    ("Port série (console)", """Branchez le câble, choisissez « Série », puis le port (bouton « Actualiser » s'il n'apparaît pas).
La vitesse dépend de l'appareil, souvent 9600 ou 115200 bauds."""),
    ("Sessions enregistrées", """Donnez un nom puis cliquez sur « Enregistrer ». « Charger » reprend les réglages, « Supprimer » les efface.
Les mots de passe ne sont jamais enregistrés."""),
    ("Onglets", """La barre du haut permet d'ouvrir, dupliquer, reconnecter ou fermer une session.
Un clic avec la molette sur un onglet le ferme."""),
    ("Copier et coller", """Sélectionnez du texte à la souris : il est copié (selon les réglages).
Clic droit : coller. Au clavier : Ctrl+Maj+C et Ctrl+Maj+V (Mac : ⌘C et ⌘V)."""),
    ("Affichage", """Ctrl et + ou - : taille de la police. F11 : plein écran.
Maj+Page préc. / Page suiv. : remonter ou descendre dans l'historique.
Les couleurs se règlent dans « Terminal / Apparence » avant d'ouvrir la session."""),
    ("Tunnels SSH", """Dans « SSH - Tunnels (ports) », choisissez le type, le port source et la destination (hôte:port).
Local : un port de votre PC mène vers la destination via le serveur.
Distant : un port du serveur mène vers la destination via votre PC.
Dynamique : proxy SOCKS5 sur votre PC (pas de destination)."""),
    ("Mises à jour", """TomSSH vérifie au lancement s'il existe une nouvelle version.
Vous pouvez aussi utiliser Aide > À propos > Rechercher une mise à jour."""),
)


class PySSHApp:
    def __init__(self, root):
        self.root = root
        root.title(APP_NAME)
        root.geometry("1050x680")
        self.req_q = queue.Queue()

        DEFAULTS["font"] = default_font()
        self.config = {"sessions": {}, "last": None}
        try:
            self.config.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except FileNotFoundError:
            pass
        except Exception:
            try:        # fichier abîmé : on le garde de côté au lieu de l'écraser
                os.replace(CONFIG_FILE, f"{CONFIG_FILE}.abime")
            except OSError:
                pass

        self._style()
        self._menu()
        self._toolbar()

        self.nb = ttk.Notebook(root)
        self.nb.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        # sur Mac avec Tk 8.6, Button-2 est le clic droit et Button-3 la molette
        middle = "<Button-3>" if IS_MAC and tk.TkVersion < 8.7 else "<Button-2>"
        self.nb.bind(middle, self._middle_close)
        self.empty = ttk.Frame(root)
        ttk.Label(self.empty, text="Aucune session ouverte", font=("TkDefaultFont", 16)
                  ).pack(pady=(120, 10))
        ttk.Button(self.empty, text="＋  Nouvelle connexion", command=self.new_connection
                   ).pack()

        self.status = tk.StringVar(value="Prêt")
        bar = ttk.Frame(root, relief="sunken", borderwidth=1, padding=2)
        bar.pack(side="bottom", fill="x")
        self.stats = tk.StringVar()
        self.state_label = ttk.Label(bar, padding=(8, 0))
        self.state_label.pack(side="right")
        ttk.Label(bar, textvariable=self.stats).pack(side="right")
        ttk.Label(bar, textvariable=self.status, anchor="w").pack(side="left", fill="x")
        self._refresh_empty()

        root.bind("<Control-t>", lambda e: self.new_connection())
        root.bind("<Control-w>", lambda e: self.close_tab())
        root.bind("<F11>", lambda e: self.toggle_fullscreen())
        root.protocol("WM_DELETE_WINDOW", self.quit)
        if IS_MAC:
            root.bind("<Command-t>", lambda e: self.new_connection())
            root.bind("<Command-w>", lambda e: self.close_tab())
            root.createcommand("::tk::mac::Quit", self.quit)     # Cmd+Q, Dock
        self.updating = False
        root.after(1500, self.check_update)    # vérification au lancement
        root.after(50, self._poll_requests)
        root.after(250, self.new_connection)
        self._tick()

    # ---- thread -> interface
    def _poll_requests(self):
        try:
            while True:
                fn, ev, box = self.req_q.get_nowait()
                try:
                    box.append(fn())
                except Exception:
                    box.append(None)
                ev.set()
        except queue.Empty:
            pass
        self.root.after(50, self._poll_requests)

    @staticmethod
    def human(n):
        for unit in ("o", "Ko", "Mo"):
            if n < 1024:
                return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}"
            n /= 1024
        return f"{n:.2f} Go"

    def show_stats(self):
        t = self.current()
        if not t:
            self.stats.set("")
            self.state_label.config(text="○ Déconnecté", foreground="#b00020")
            return
        t.update_stats()
        lost = t.state == "closed" and t.conn and t.conn.lost
        text, color = {"connected": ("● Connecté", "#1b7f2a"), "init": ("… Connexion", "#b36b00"),
                       "closed": ("○ Déconnecté", "#b00020")}[t.state]
        if lost:
            text = "✖ Connexion perdue"
        self.state_label.config(text=text, foreground=color)
        c, h = t.cfg, self.human
        if c["protocol"] == "Série":
            who = f"{c['serial_port']} @ {c['baud']}"
        else:
            user = c["user"] + "@" if c.get("user") else ""
            who = f"{user}{c['host']}:{c['port']}"
        sec = int((t.t1 or time.monotonic()) - t.t0) if t.t0 else 0
        live = t.state == "connected"
        self.stats.set(
            f"{c['protocol']} {who}  |  {sec // 3600:02}:{sec // 60 % 60:02}:{sec % 60:02}  |  "
            f"↓ {h(t.down if live else 0)}/s  ↑ {h(t.up if live else 0)}/s  |  "
            f"Pic {h(t.peak)}/s  |  Total ↓ {h(getattr(t.conn, 'rx', 0))} "
            f"↑ {h(getattr(t.conn, 'tx', 0))}")

    def _tick(self):
        self.show_stats()
        self.root.after(1000, self._tick)

    def ask_main(self, fn):
        ev, box = threading.Event(), []
        self.req_q.put((fn, ev, box))
        ev.wait()
        return box[0] if box else None

    def ask(self, prompt, secret=False, title=APP_NAME):
        return self.ask_main(lambda: simpledialog.askstring(
            title, prompt, show="•" if secret else None, parent=self.root))

    # ---- interface
    def _style(self):
        st = ttk.Style()
        if sys.platform.startswith("linux"):
            try:
                st.theme_use("clam")
            except tk.TclError:
                pass
        st.configure("TNotebook.Tab", padding=(12, 5))

    def _menu(self):
        def accel(other):
            # Mac : pas d'accélérateur, sinon le menu et le clavier agiraient deux fois
            return {} if IS_MAC else {"accelerator": other}
        m = tk.Menu(self.root)
        s = tk.Menu(m, tearoff=0)
        s.add_command(label="Nouvelle connexion…", **accel("Ctrl+T"), command=self.new_connection)
        s.add_command(label="Dupliquer l'onglet", command=self.duplicate_tab)
        s.add_command(label="Reconnecter", command=self.reconnect_tab)
        s.add_command(label="Fermer l'onglet", **accel("Ctrl+W"), command=self.close_tab)
        s.add_separator()
        s.add_command(label="Quitter", command=self.quit)
        m.add_cascade(label="Session", menu=s)
        e = tk.Menu(m, tearoff=0)
        e.add_command(label="Copier", **accel("Ctrl+Maj+C"), command=lambda: self._tab_do("copy"))
        e.add_command(label="Coller", **accel("Ctrl+Maj+V"), command=lambda: self._tab_do("paste"))
        e.add_command(label="Effacer l'historique", command=lambda: self._tab_do("clear_history"))
        m.add_cascade(label="Édition", menu=e)
        a = tk.Menu(m, tearoff=0)
        a.add_command(label="Agrandir la police", **accel("Ctrl++"), command=lambda: self.zoom(1))
        a.add_command(label="Réduire la police", **accel("Ctrl+-"), command=lambda: self.zoom(-1))
        a.add_command(label="Plein écran", accelerator="F11", command=self.toggle_fullscreen)
        m.add_cascade(label="Affichage", menu=a)
        h = tk.Menu(m, tearoff=0)
        h.add_command(label="Guide d'utilisation", command=self.show_guide)
        h.add_command(label="Aide en ligne (site web)",
                      command=lambda: self.open_url(WEBSITE_URL, self.root))
        h.add_separator()
        h.add_command(label="À propos", command=self.show_about)
        m.add_cascade(label="Aide", menu=h)
        self.root.config(menu=m)

    def show_guide(self):
        old = getattr(self, "guide_win", None)
        if old and old.winfo_exists():          # déjà ouvert : on le ramène devant
            old.lift()
            old.focus_set()
            return
        win = self.guide_win = tk.Toplevel(self.root)
        win.title(f"Guide d'utilisation de {APP_NAME}")
        win.geometry("640x520")
        win.transient(self.root)
        sb = ttk.Scrollbar(win)
        sb.pack(side="right", fill="y")
        t = tk.Text(win, wrap="word", padx=18, pady=10, bd=0, font="TkDefaultFont",
                    yscrollcommand=sb.set)
        t.pack(side="left", fill="both", expand=True)
        sb.config(command=t.yview)
        t.tag_configure("titre", font=("TkDefaultFont", 13, "bold"), spacing1=12, spacing3=4)
        for title, body in GUIDE:
            t.insert("end", title + "\n", "titre")
            t.insert("end", body + "\n")
        t.config(state="disabled")              # lecture seule
        win.bind("<Escape>", lambda e: win.destroy())
        t.focus_set()

    def show_about(self):
        win = tk.Toplevel(self.root)
        win.title(f"À propos de {APP_NAME}")
        win.resizable(False, False)
        win.transient(self.root)
        f = ttk.Frame(win, padding=24)
        f.pack()
        win.logo = tk.PhotoImage(data=LOGO_PNG)
        ttk.Label(f, image=win.logo).pack(pady=(0, 8))
        ttk.Label(f, text=APP_NAME, font=("TkDefaultFont", 18, "bold")).pack()
        ttk.Label(f, text=f"Version {APP_VERSION}\nClient SSH / Telnet / Raw / Série",
                  justify="center").pack(pady=(2, 12))
        ttk.Label(f, text=f"Communauté : {COMMUNITY_NAME}\nDéveloppeur (GitHub) : {GITHUB_USER}",
                  justify="center").pack(pady=(0, 12))
        for text, url in (("Voir le GitHub", GITHUB_URL),
                          ("Rejoindre la communauté", COMMUNITY_URL)):
            ttk.Button(f, text=text, width=36, command=lambda u=url: self.open_url(u, win)
                       ).pack(pady=3)
        ttk.Button(f, text="Rechercher une mise à jour", width=36,
                   command=lambda: (win.destroy(), self.check_update(manual=True))).pack(pady=3)
        ttk.Button(f, text="Fermer", command=win.destroy).pack(pady=(12, 0))
        win.bind("<Escape>", lambda e: win.destroy())
        win.after(50, win.grab_set)

    @staticmethod
    def open_url(url, parent):
        if not webbrowser.open(url):
            messagebox.showinfo(APP_NAME, f"Ouvrez cette adresse :\n{url}", parent=parent)

    def _toolbar(self):
        bar = ttk.Frame(self.root, padding=(6, 4))
        bar.pack(side="top", fill="x")
        for text, cmd in (("＋ Nouvelle connexion", self.new_connection),
                          ("⧉ Dupliquer", self.duplicate_tab),
                          ("⟳ Reconnecter", self.reconnect_tab),
                          ("✕ Fermer l'onglet", self.close_tab)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=(0, 6))

    # ---- onglets
    def current(self):
        sel = self.nb.select()
        return self.nb.nametowidget(sel) if sel else None

    def _tab_do(self, method):
        t = self.current()
        if t:
            getattr(t, method)()

    def new_connection(self, initial=None):
        dlg = ConfigDialog(self, initial or self.config.get("last"))
        self.root.wait_window(dlg)
        if dlg.result:
            self.config["last"] = sanitize(dlg.result)
            self.save_config()
            self.add_tab(dlg.result)

    def add_tab(self, cfg):
        tab = TerminalTab(self, self.nb, cfg)
        self.nb.add(tab, text=tab.title())
        self.nb.select(tab)
        self._refresh_empty()
        self.root.update_idletasks()
        tab.after(120, tab.start)

    def duplicate_tab(self):
        t = self.current()
        if t:
            self.add_tab(t.cfg)

    def reconnect_tab(self):
        t = self.current()
        if t:
            t.reconnect()

    def close_tab(self, tab=None):
        tab = tab or self.current()
        if not tab:
            return
        tab.close()
        self.nb.forget(tab)
        tab.destroy()
        self._refresh_empty()

    def _middle_close(self, e):
        try:
            idx = self.nb.index(f"@{e.x},{e.y}")
            self.close_tab(self.nb.nametowidget(self.nb.tabs()[idx]))
        except tk.TclError:
            pass

    def _refresh_empty(self):
        if self.nb.tabs():
            self.empty.pack_forget()
            self.nb.pack(fill="both", expand=True)
        else:
            self.nb.pack_forget()
            self.empty.pack(fill="both", expand=True)
            self.status.set("Prêt")
            if hasattr(self, "state_label"):
                self.show_stats()

    def _on_tab_changed(self, _e=None):
        t = self.current()
        if t:
            self.refresh_tab(t)
            t.after(50, t.text.focus_set)

    def refresh_tab(self, tab):
        icon = {"connected": "● ", "closed": "○ ", "init": "… "}.get(tab.state, "")
        try:
            self.nb.tab(tab, text=icon + tab.title())
        except tk.TclError:
            return
        if tab is self.current():
            self.status.set(f"Terminal {tab.screen.columns}×{tab.screen.lines}")
            self.show_stats()

    def zoom(self, d):
        t = self.current()
        if t:
            t.set_font_size(int(t.cfg["size"]) + d)

    def toggle_fullscreen(self):
        self.root.attributes("-fullscreen", not self.root.attributes("-fullscreen"))

    def save_config(self):
        try:
            tmp = Path(f"{CONFIG_FILE}.tmp")
            tmp.write_text(json.dumps(self.config, indent=2, ensure_ascii=False),
                           encoding="utf-8")
            os.replace(tmp, CONFIG_FILE)
        except Exception:
            pass

    # ---- mises à jour
    def check_update(self, manual=False):
        """Au démarrage : silencieux s'il n'y a rien. manual=True : répond toujours."""
        if self.updating:
            return
        self.updating = True

        def done(release, error):
            self.updating = False
            if error:
                if manual:
                    messagebox.showwarning(
                        APP_NAME, f"Impossible de vérifier les mises à jour.\n\n{error}",
                        parent=self.root)
                return
            latest = release.get("tag_name", "")
            if version_tuple(latest) <= version_tuple(APP_VERSION):
                if manual:
                    messagebox.showinfo(APP_NAME, f"TomSSH est à jour (version {APP_VERSION}).",
                                        parent=self.root)
                return
            if messagebox.askyesno(
                    "Mise à jour disponible",
                    f"La version {latest} de TomSSH est disponible.\n"
                    f"Vous avez la version {APP_VERSION}.\n\nVoulez-vous mettre à jour ?",
                    parent=self.root.grab_current() or self.root):
                self.install_update(release)

        run_in_background(self.root, fetch_latest_release, done)

    def install_update(self, release):
        if IS_MAC:          # ex. : TomSSH-mac-arm64.dmg
            start, end = "tomssh-mac", f"-{platform.machine()}.dmg".lower()
        else:
            start, end = "tomssh-setup", ".exe"
        asset = next((a for a in release.get("assets", [])
                      if a["name"].lower().startswith(start)
                      and a["name"].lower().endswith(end)), None)
        if not asset or not (IS_MAC or sys.platform.startswith("win")):
            self.open_url(RELEASES_URL, self.root)
            return
        self.updating = True
        progress, cancel = [0], threading.Event()
        win = tk.Toplevel(self.root)
        win.title("Mise à jour")
        win.resizable(False, False)
        win.transient(self.root)
        ttk.Label(win, text="Téléchargement de la mise à jour…", padding=16).pack()
        bar = ttk.Progressbar(win, length=320, maximum=100)
        bar.pack(padx=16)
        ttk.Button(win, text="Annuler", command=lambda: cancel.set()).pack(pady=12)
        win.protocol("WM_DELETE_WINDOW", cancel.set)
        previous = self.root.grab_current()     # ex. : « Nouvelle connexion »
        win.wait_visibility()
        win.grab_set()

        def tick():
            if win.winfo_exists():
                bar["value"] = progress[0]

        def done(path, error):
            self.updating = False
            win.destroy()
            if previous and previous.winfo_exists():
                previous.grab_set()
            if cancel.is_set():
                return
            if error:
                messagebox.showerror(APP_NAME, f"La mise à jour a échoué.\n\n{error}",
                                     parent=self.root)
                return
            if not self.confirm_quit():
                return
            try:
                if IS_MAC:
                    messagebox.showinfo(
                        APP_NAME, "TomSSH va se fermer et ouvrir la nouvelle version.\n\n"
                        "Glissez TomSSH dans Applications puis choisissez « Remplacer ».",
                        parent=self.root)
                    subprocess.run(["open", str(path)], check=True)
                else:
                    os.startfile(path)      # lance l'installateur Windows
            except (OSError, subprocess.CalledProcessError) as e:
                messagebox.showerror(APP_NAME, f"Impossible de lancer l'installateur.\n\n{e}",
                                     parent=self.root)
                return
            self.shutdown()

        run_in_background(self.root, lambda: download_installer(asset, progress, cancel),
                          done, tick)

    def confirm_quit(self):
        alive = [t for t in self.nb.winfo_children() if isinstance(t, TerminalTab)
                 and t.state == "connected"]
        if alive and not messagebox.askyesno(
                APP_NAME, f"{len(alive)} session(s) active(s). Quitter quand même ?",
                parent=self.root):
            return False
        return True

    def quit(self):
        if self.confirm_quit():
            self.shutdown()

    def shutdown(self):
        for t in list(self.nb.winfo_children()):
            if isinstance(t, TerminalTab):
                t.close()
        self.root.destroy()


def set_icon(root):
    # plusieurs tailles créées depuis le logo intégré (96 px) : aucun fichier .ico requis
    try:
        logo = tk.PhotoImage(data=LOGO_PNG)
        root.app_icons = [logo.subsample(n) for n in (6, 3, 2)] + [logo]   # 16, 32, 48, 96
        root.iconphoto(True, *root.app_icons)
    except tk.TclError:
        pass


def hide_console():
    """Windows : évite la fenêtre CMD. Renvoie True si le programme a été relancé."""
    if not sys.platform.startswith("win"):
        return False
    try:
        if getattr(sys, "frozen", False):
            import ctypes
            k32 = ctypes.windll.kernel32
            pids = (ctypes.c_uint * 4)()
            hwnd = k32.GetConsoleWindow()
            # console créée pour TomSSH seul (pas un terminal ouvert par l'utilisateur)
            if hwnd and k32.GetConsoleProcessList(pids, 4) <= 2:
                ctypes.windll.user32.ShowWindow(hwnd, 0)
        elif Path(sys.executable).name.lower() == "python.exe":
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            if pythonw.exists():
                subprocess.Popen([str(pythonw), str(Path(__file__).resolve()), *sys.argv[1:]])
                return True
    except OSError:
        pass
    return False


def main():
    if hide_console():
        return
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    set_icon(root)
    try:
        if not load_deps(root):
            root.destroy()
            return
        PySSHApp(root)
        root.mainloop()
    except Exception:
        err = traceback.format_exc()
        try:
            LOG_FILE.write_text(err, encoding="utf-8")
        except Exception:
            pass
        messagebox.showerror(APP_NAME, f"Erreur au démarrage :\n\n{err[-800:]}\n\n"
                                       f"(copie dans {LOG_FILE})")


if __name__ == "__main__":
    main()
