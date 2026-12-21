"""Un port est-il libre ? On essaie de l'ouvrir un instant, puis on le rend."""

import errno
import socket
import sys

PORT_FREE = "free"
PORT_BUSY = "busy"
PORT_DENIED = "denied"
CONNECT_TIMEOUT_SECONDS = 0.5
# Windows : WSAEADDRINUSE et WSAEACCES (port réservé par le système)
_BUSY_ERRORS = (errno.EADDRINUSE, 10048)
_DENIED_ERRORS = (errno.EACCES, 10013)


def _answers(port: int) -> bool:
    """macOS et Windows laissent ouvrir 0.0.0.0 quand un autre écoute sur 127.0.0.1 ; pas Linux."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.settimeout(CONNECT_TIMEOUT_SECONDS)
        return client.connect_ex(("127.0.0.1", port)) == 0


def probe_port(port: int, platform: str = sys.platform) -> str:
    if platform != "linux" and _answers(port):
        return PORT_BUSY
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        if platform != "win32":
            # Un port tout juste libéré (TIME_WAIT) n'est pas pris ; sous Windows, cette option
            # laisserait au contraire prendre un port occupé
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            server.bind(("0.0.0.0", port))
        except OSError as error:
            if error.errno in _BUSY_ERRORS:
                return PORT_BUSY
            return PORT_DENIED if error.errno in _DENIED_ERRORS else PORT_FREE
    return PORT_FREE
