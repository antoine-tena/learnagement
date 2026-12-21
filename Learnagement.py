# coding=utf-8

# Learnagement.py

import logging
import os

from launcher.cli import cli
from launcher.config import RED, NC
from launcher.tools import __protect_tty__


logging.basicConfig(format=f'{RED}Learnagement   |{NC}  %(asctime)s,%(msecs)03d - %(levelname)s - %(message)s',
                    level=logging.INFO,
                    datefmt='%Y-%m-%d %H:%M:%S'
                    )


ALGORITHM = "HS256"
MIN_KEY_BYTES = 32   # RFC 7518 §3.2 pour HS256
DEFAULT_SESSION_TIMEOUT = 300
MAX_SESSION_TIMEOUT = 60 * 60 * 24 * 1   # 1 jours


@cli.command()
def gui():
    """Lance l'interface graphique click-gui-runner pour explorer cette application."""
    from click_gui_runner.__main__ import main
    path = os.path.abspath(__file__)
    main(caller=path)


import signal

def handle_signal(signum, _frame):
    raise KeyboardInterrupt

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)
    if os.name != "nt":
        __protect_tty__()
    cli()
