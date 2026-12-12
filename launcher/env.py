# env.py
import logging
import os
import re
import shutil

from launcher import config
import dotenv
#from dotenv import dotenv_values
#from sympy.polys.domains import domain
from launcher.tools import get_local_ip_and_hostname, __generate_secret__, __ask
from launcher.config import GREEN, YELLOW, NC, containers, container_app_dirs, envs, RED


def __ask_traefik_mode() -> str:
    """Demande le mode Traefik de la prod et refuse toute valeur invalide."""
    while True:
        mode = (__ask("Traefik mode ([local], domain): ") or "local").strip().lower()
        if mode in ("local", "domain"):
            return mode
        print(f"{YELLOW}Invalid mode '{mode}', expected 'local' or 'domain'{NC}")

############################
# URLs publiques
############################


# Fronts exposés : clé URL -> (clé port, clé sous-domaine, clé protocole)
_FRONTS = {
    "FRONT_PHP_URL":  ("FRONT_PHP_PORT",  "FRONT_PHP_SUBDOMAIN",  "FRONT_PHP_PROTOCOL"),
    "FRONT_DASH_URL": ("FRONT_DASH_PORT", "FRONT_DASH_SUBDOMAIN", "DASH_PHP_PROTOCOL"),
}


def __require(env_vars: dict, key: str) -> str:
    """Retourne env_vars[key] ou lève une erreur explicite si la clé est absente/vide."""
    value = env_vars.get(key)
    if not value:
        raise ValueError(f"Variable d'environnement requise manquante pour construire les URLs : '{key}'")
    return str(value)


def __build_url(protocol: str, host: str, port: str | None = None) -> str:
    """Construit une URL, en omettant le port s'il est absent ou par défaut (80/443)."""
    if port:
        return f"{protocol}://{host}:{port}"
    return f"{protocol}://{host}"


def __public_urls(env_vars: dict, env: str) -> dict:
    """
    Calcule les URLs publiques réellement utilisables (protocole inclus) :

      dev / autres : http://<host>:<port>
      prod/local   : https://<host>:<port>          (accès par port, sans DNS)
      prod/domain  : https://<sous-domaine>.<DOMAIN> (INSTANCE_URL : https://<DOMAIN>)

    Doit être appelée sur les variables FINALES (après fusion avec .env_<env>.env),
    sinon un port surchargé par l'environnement spécifique serait ignoré.

    Retourne aussi les variables *_PROTOCOL, cohérentes avec les URLs.
    """
    is_prod = env == "prod"
    domain_mode = is_prod and env_vars.get("TRAEFIK_MODE") == "domain"
    protocol = "https" if is_prod else "http"

    urls = {"INSTANCE_PROTOCOL": protocol}

    if domain_mode:
        domain = __require(env_vars, "DOMAIN")
        urls["INSTANCE_URL"] = __build_url(protocol, domain)
    else:
        host = __require(env_vars, "INSTANCE_HOST")
        urls["INSTANCE_URL"] = __build_url(protocol, host, env_vars.get("INSTANCE_PORT"))

    for url_key, (port_key, subdomain_key, protocol_key) in _FRONTS.items():
        urls[protocol_key] = protocol
        if domain_mode:
            fqdn = f"{__require(env_vars, subdomain_key)}.{__require(env_vars, 'DOMAIN')}"
            urls[url_key] = __build_url(protocol, fqdn)
        else:
            urls[url_key] = __build_url(protocol,
                                        __require(env_vars, "INSTANCE_HOST"),
                                        __require(env_vars, port_key))
    return urls

############################
# Manage existing env files
############################

def __scan_envs(directory="."):
    # Scan all spécific environments like dev, prod (that are defaults and already in envs) and add them in envs
    # A specific environment is defined by a .env file with a name like .env_xxxxx.env (ex .env_lnm.env)
    ## Each defined variable in specific environment will replace its default value in .env
    for filename in os.listdir(directory):
        match = re.match(r'^\.env_([a-z]+)\.env$', filename)
        if match:
            envs.add(match.group(1))

def __load_env_parts(directory=".", base=None) -> dict:
    """
    Charge tous les fichiers « parts » d'environnement d'un répertoire.

    Une part d'environnement est un fichier nommé `.env.<part>` (ex. `.env.git`).
    Les parts sont des COMPLÉMENTS au fichier `.env` de base : elles ne doivent
    jamais redéfinir une clé déjà définie. Toute redéfinition (entre parts, ou
    entre une part et la base) lève une EnvConflictError.

    Args:
        directory: Répertoire où chercher les fichiers `.env.<part>`.
        base:      Dictionnaire de la base `.env` déjà chargée (clés interdites
                   de redéfinition). Si None, aucune base n'est considérée.

    Returns:
        Dictionnaire {clé: valeur} contenant l'union de toutes les parts.

    Raises:
        EnvConflictError: si une clé est définie plusieurs fois.
    """
    base = base or {}
    env_vars = {}

    # Ordre déterministe, sinon la notion d'erreur serait instable
    for filename in sorted(os.listdir(directory)):
        match = re.match(r'^\.env\.([a-z]+)$', filename)
        if not match:
            continue

        filepath = os.path.join(directory, filename)
        if not os.path.isfile(filepath):
            continue

        part_vars = __load_env_file(filepath)
        for key, value in part_vars.items():
            if key in base:
                raise ValueError(
                    f"La clé '{key}' définie dans '{filename}' est déjà définie dans le fichier .env de base."
                )
            if key in env_vars:
                raise ValueError(
                    f"La clé '{key}' est définie plusieurs fois dans les parts d'environnement (au moins dans '{filename}')."
                )
            env_vars[key] = value

    return env_vars

def __load_all_env(directory=".") -> dict:
    """
    Charge la base `.env` puis les parts `.env.<part>` (compléments).
    Toute redéfinition entre les deux lève une EnvConflictError.
    """
    base_env = {}
    base_path = os.path.join(directory, ".env")
    if os.path.isfile(base_path):
        base_env = __load_env_file(base_path)

    parts_env = __load_env_parts(directory, base=base_env)

    return {**base_env, **parts_env}


def __load_env_file(filepath: str) -> dict:
    """
    Lit un fichier env et retourne son contenu sous forme de dictionnaire.
    Ignore les lignes vides et les commentaires (commençant par #).

    Args:
        filepath: Chemin vers le fichier .env

    Returns:
        Dictionnaire {clé: valeur} des variables d'environnement
    """
    env_vars = {}

    with open(filepath, 'r', encoding='utf-8') as f:
        logging.info(f"load env {filepath} as dict")
        for line in f:
            line = line.strip()

            # Ignorer les lignes vides et les commentaires
            if not line or line.startswith('#'):
                continue

            # Séparer sur le premier '=' uniquement
            if '=' not in line:
                continue

            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip()

            # Supprimer les guillemets entourants si présents
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]

            env_vars[key] = value

    return env_vars


def save_env_file(env_vars: dict, filepath: str=".env") -> None:
    """
    Sauvegarde un dictionnaire sous forme de fichier .env.

    Args:
        env_vars: Dictionnaire {clé: valeur} des variables d'environnement
        filepath: Chemin vers le fichier .env à créer/écraser
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        for key, value in env_vars.items():

            if "$" in str(value):
                f.write(f"{key}='{value}'\n")
            elif ' ' in str(value):
                f.write(f'{key}="{value}"\n')
            else:
                f.write(f'{key}={value}\n')


def __set_env(env_vars: dict, filepath: str) -> dict:
    """
    Met à jour un dictionnaire de variables d'environnement avec les valeurs
    contenues dans un fichier .env. Seules les clés déjà présentes dans le
    dictionnaire sont mises à jour.

    Args:
        env_vars: Dictionnaire de référence {clé: valeur}
        filepath: Chemin vers le fichier .env source

    Returns:
        Nouveau dictionnaire avec les valeurs mises à jour
    """
    file_vars = __load_env_file(filepath)

    return {
        key: file_vars.get(key, value)
        for key, value in env_vars.items()
    }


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


def remove_env_file():
    try:
        if os.path.exists(".env"):
            os.remove(".env")
        if os.path.exists(".env_dev.env"):
            os.remove(".env_dev.env")
        if os.path.exists(".env_prod.env"):
            os.remove(".env_prod.env")
    except FileNotFoundError as e:
        logging.exception(e)


def load_env(env: str | None = None):
    if not os.path.exists(".env"):

        if not env:
            print(f"{YELLOW}env file doesn't exist and environment not specified.{NC}")
            env = __ask(f"Give the required environment {envs}: ").lower()

        env_vars = __generate_base_env(env)

        if not os.path.exists(f".env_{env}.env"):
            logging.error(f"{RED}Specific env file '.env_{env}.env' doesn't exist{NC}")
            exit()
        env_vars = __set_env(env_vars, f".env_{env}.env")

        # remove unset env vars (key==value)
        env_vars ={k: v for k, v in env_vars.items() if k != v}
        save_env_file(env_vars, ".env")
    else:
        logging.info("environment already exists")

    dotenv.load_dotenv()

def previous_env()->dict:
    """
    :return: env without loading environment
    """
    envs = __load_env_file(".env")
    return envs