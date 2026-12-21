import os

import dotenv

from launcher.security.local_cert import generate_traefik_local_cert
from launcher.security.self_signed import generate_internal_cert, generate_external_cert


########################################
# Point d'entrée
########################################

if __name__ == "__main__":
    dotenv.load_dotenv()

    env = os.getenv("ENV", "dev")
    mode = (os.getenv("TRAEFIK_MODE") or ("none" if env == "dev" else "local")).strip().lower()

    generate_internal_cert()
    generate_external_cert(domain=os.environ["INSTANCE_HOST"], public_ip=os.environ["INSTANCE_IP"])

    # Traefik en mode local : cert signé par la CA locale (le mode 'domain' utilise Let's Encrypt)
    if mode == "local":
        generate_traefik_local_cert()

    # ToDo
    # Anciennes fonctions: generate_self_signed_cert met ca = True sur un certificat feuille, ce qui est déconseillé. Cela n'impacte pas Traefik, mais vous pouvez le passer à False pour le certificat externe si vous le souhaitez.
    # Versions: not_valid_after_utc nécessite cryptography >= 42, sinon utilisez not_valid_after(date naïve en UTC).
