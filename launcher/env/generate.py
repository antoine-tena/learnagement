import os
import shutil

from launcher import config
from launcher.config import YELLOW, NC
from launcher.env.files import __load_env_parts, __load_env_file, save_env_file, __set_env
from launcher.env.public_urls import __public_urls
from launcher.tools import get_local_ip_and_hostname, __generate_secret__, __ask


def __ask_traefik_mode() -> str:
    """Demande le mode Traefik de la prod et refuse toute valeur invalide."""
    while True:
        mode = (__ask("Traefik mode ([local], domain): ") or "local").strip().lower()
        if mode in ("local", "domain"):
            return mode
        print(f"{YELLOW}Invalid mode '{mode}', expected 'local' or 'domain'{NC}")


def __generate_base_env(env: str) ->dict :
    """
    Gènère la base de l'environnement à partir du fichier deploy/env.skeleton.
    Ce fichier définit les nom de toutes les variables qui existe dans learnagement et leur valeur par défaut si elles en ont

    Les valeurs spécifique de l'environment choisi replaceront ou définiront les valeurs par défaut

    :param env: environnement de déploiement, il en existe 2 par défaut dev et prod
    :return: dictionnaire des variables d'environnement
    """
    default_env_vars = __load_env_file("deploy/env.skeleton")

    if not os.path.exists(f".env_{env}.env") and os.path.exists(f"deploy/env.{env}"):
         shutil.copy(f"deploy/env.{env}", f".env_{env}.env")
    if os.path.exists(f".env_{env}.env"):
        default_env_vars = __set_env(default_env_vars, f".env_{env}.env")

    # Instance

    instance_name = env
    default_env_vars["INSTANCE_NAME"] = instance_name
    default_env_vars["COMPOSE_PROJECT_NAME"] = f"learnagement_{instance_name}"

    default_env_vars["CAS_SERVICE_TOKEN"] = str(__generate_secret__( info = "CAS Generated Encryption Key").hex())
    default_env_vars["JWT_SIGNING_KEY"] = str(__generate_secret__( info = "LNM Generated Encryption Key").hex())
    default_env_vars["NEXTAUTH_SECRET"] = str(__generate_secret__( info = "NextAuth.js Generated Encryption Key").hex())
    default_env_vars["INTERNAL_PROXY_SECRET"] = str(__generate_secret__( info = "Proxy IP authentifie l'en-tête X-Client-IP").hex())

    default_env_vars["INSTANCE_IP"], default_env_vars["INSTANCE_HOST"] = get_local_ip_and_hostname()

    # MySQL
    default_env_vars["MYSQL_SERVER"] = f"learnagement_data_mysql_{instance_name}"
    default_env_vars["MYSQL_ROOT_PASSWORD"] = __ask("MySQL Root password: ", secret=True)
    default_env_vars["MYSQL_USER_PASSWORD"] = __ask("Give the MySQL User password: ", secret=True)
    default_env_vars["LEARNAGEMENT_ADMINISTRATOR_PASSWORD"] =  __ask("Give the Learnagement Administrator password: ", secret=True)

    # prod : Traefik, domaine (phpMyAdmin reste hors Traefik, sur 127.0.0.1)
    traefik_mode = None
    if env in config.prod_envs:
        traefik_mode = __ask_traefik_mode()
        default_env_vars["TRAEFIK_MODE"] = traefik_mode
        if traefik_mode == "domain":
            default_env_vars["DOMAIN"] = __ask("App domain (ex: learnagement.fr): ")
            default_env_vars["ACME_EMAIL"] = __ask("ACME mail (ex: toto@learnagement.fr): ")
        else:
            default_env_vars["DOMAIN"] = "localhost"

    # URLs canoniques, calculées une seule fois selon le mode
    default_env_vars.update(__public_urls(default_env_vars, env))


    #ToDo check if passwords are different if prod env
    # ...

    # Backend
    default_env_vars["BACKEND_PYTHON_DOCKER_URL"] = f"learnagement_backend_python_{instance_name}"

    save_env_file(default_env_vars, filepath=".env.default")

    return __load_env_parts()
