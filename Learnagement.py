# coding=utf-8

# Learnagement.py

import glob
import logging
import os
import sys
import shutil
import subprocess
import datetime

import db_backup
import docker
import docker_compose
import dotenv
import asyncio
import click
from click_default_group import DefaultGroup

from docker import __is_traefik_up, __wait_for_mysql_healthy__
#from dotenv import load_dotenv
from env import remove_env_file, load_env, previous_env
from git import __get_git_branch
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
from pathlib import Path

from config import RED, GREEN, YELLOW, NC, containers, envs
from tools import __protect_tty__

logging.basicConfig(format=f'{RED}Learnagement   |{NC}  %(asctime)s,%(msecs)03d - %(levelname)s - %(message)s',
                    level=logging.INFO,
                    datefmt='%Y-%m-%d %H:%M:%S'
                    )


from pathlib import Path
ROOT = Path(__file__).resolve().parent
DOCKER_DIR = ROOT / "docker"
DB_DIR = ROOT / "db"

ALGORITHM = "HS256"
MIN_KEY_BYTES = 32   # RFC 7518 §3.2 pour HS256
DEFAULT_SESSION_TIMEOUT = 300
MAX_SESSION_TIMEOUT = 60 * 60 * 24 * 1   # 1 jours

#############################################################
# Lernagement security

def __check_certificates():
    dotenv.load_dotenv()
    if os.environ["ENV"] != "prod" and (not os.path.exists(os.environ["SSL_INTERNAL_DIR"] + "cert.pem")
                                        or  not os.path.exists(os.environ["SSL_INTERNAL_DIR"] + "key.pem")
                                        or not os.path.exists(os.environ["SSL_EXTERNAL_DIR"] + "cert.pem")
                                        or  not os.path.exists(os.environ["SSL_EXTERNAL_DIR"] + "key.pem")):
        logging.error("Certificate not found. Please run learnagement.py first.")
        sys.exit(1)

def __security_check():
    dotenv.load_dotenv()
    git_branch = __get_git_branch()
    if git_branch == "main" :
        if os.environ["ENV"] !="prod" :
            logging.error(f"{RED}SECURITY ALERT: App run from main branch without 'ENV' environment variable set as 'prod'{NC}")
            exit(1)

    elif git_branch == "prerelease":
        if os.environ["ENV"] != "prod":
            logging.warning(f"{YELLOW}SECURITY WARNING: App run from prerelease branch without 'ENV' environment variable set as 'prod'{NC}")

    else:
        logging.info(f"{GREEN}App run from '{git_branch}' branch with '{os.environ['ENV']}' environment{NC}")

# logging urls
def __env_url(key: str) -> str | None:
    """URL calculée par env.py (absente ou non renseignée => None)."""
    value = os.getenv(key, "")
    return value if value and value != key else None


async def __log_access_urls__():
    """
    Affiche les URLs réellement utilisables, calculées par env.py selon le mode :
      dev          : http://<host>:<port>
      prod/local   : https://<host>:<port>  (accès par port, sans sous-domaine)
      prod/domain  : https://<sous-domaine>.<DOMAIN>
    phpMyAdmin n'est jamais derrière Traefik : 127.0.0.1 uniquement, dans tous les modes.
    """
    running = containers[os.environ["ENV"]]
    mode = os.getenv("TRAEFIK_MODE") or "none"
    with_traefik = mode in ("local", "domain") and "reverse_proxy_traefik" in running

    if with_traefik:
        if await asyncio.to_thread(__is_traefik_up):
            logging.info(f"{GREEN}Traefik is running (dashboard: "
                         f"http://127.0.0.1:{os.getenv('TRAEFIK_API_PORT', '8080')}/dashboard/){NC}")
        else:
            logging.warning(f"{YELLOW}Traefik is not responding, the URLs below may be unreachable{NC}")

    services = [
        ("front_php", "Web app", "FRONT_PHP_URL"),
        ("front_dashplotly", "Dash", "FRONT_DASH_URL"),
        ("front_nextjs", "NextJS", "FRONT_NEXTAUTH_URL"),
    ]
    logging.info(f"{GREEN}Services available on:{NC}")
    for container, label, key in services:
        url = __env_url(key)
        if container in running and url:
            logging.info(f"{GREEN}  - {label:<10} {url}{NC}")
    if "phpmyadmin" in running:
        port = os.environ["PHPMYADMIN_PORT"]
        logging.info(f"{GREEN}  - {'phpMyAdmin':<10} http://127.0.0.1:{port} "
                     f"(from another computer: ssh -L {port}:127.0.0.1:{port} <user>@<server>){NC}")


#############################################################
# Lernagement BD

password_hash = PasswordHash((BcryptHasher(),))

def __set_lnm_administrator__():
    admin_passwd = os.environ["LEARNAGEMENT_ADMINISTRATOR_PASSWORD"]
    hashed_passwd = password_hash.hash(admin_passwd)

    request = f"""INSERT INTO `LNM_administratif`(`id_administratif`, `nom`, `prenom`, `mail`, `login`, `password`, `password_updated`)
                VALUES(NULL, 'Administrator', 'Administrator', 'administrator@lnm.fr', NULL, '{hashed_passwd}', '0')"""

    container_name = os.environ["MYSQL_SERVER"]
    db_user = os.environ["MYSQL_USER_LOGIN"]
    db_password = os.environ["MYSQL_USER_PASSWORD"]
    db_name = os.environ["MYSQL_DB"]

    cmd = os.environ["DOCKER_COMMAND"].split(" ") + [
        "exec", "-i", container_name,
        "mysql", "-u", db_user, f"-p{db_password}", db_name,
        "-e", request
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        stderr = result.stderr.strip()

        # Code MySQL 1062 = Duplicate entry -> l'administrateur existe déjà, ce n'est pas une erreur
        if "1062" in stderr or "Duplicate entry" in stderr:
            logging.info(f"{GREEN}L'administrateur existe déjà, aucune action nécessaire.{NC}")
            return None
        logging.info(f"{RED}Add administrator: {result.stderr.strip()}{NC}")
        raise RuntimeError(result.stderr.strip())

    logging.info(f"{GREEN}Administrator added{NC}")

    return result.stdout


async def __set_lnm_administrator_with_retry__(max_retries: int = 10, retry_delay: int = 3):
    """Insère l'administrateur, avec retry en cas d'erreur SQL transitoire
    (ex: table pas encore créée par un script d'init concurrent)."""
    last_error = None

    for attempt in range(1, max_retries + 1):
        logging.info("Tentative d'ajout de l'Administrateur")
        try:
            result = await asyncio.to_thread(__set_lnm_administrator__)
            return result
        except RuntimeError as e:
            last_error = e
            error_msg = str(e).lower()

            # Erreurs transitoires connues : table absente, connexion pas encore prête
            transient_errors = ["doesn't exist", "unknown database", "can't connect", "access denied"]
            is_transient = any(err in error_msg for err in transient_errors)

            if not is_transient:
                # Erreur non transitoire (ex: doublon si déjà inséré) -> on arrête direct
                raise

            if attempt < max_retries:
                await asyncio.sleep(retry_delay)

    raise RuntimeError(
        f"Échec de l'insertion de l'administrateur après {max_retries} tentatives. "
        f"Dernière erreur : {last_error}"
    )


# async def __setup_administrator_when_ready__(docker_option):
#     task = asyncio.create_task(__run_dockers__(docker_option))
#     await task
#
#     container_name = "learnagement_mysql_" + os.environ["INSTANCE_NAME"]
#     await __wait_for_mysql_healthy__(container_name)
#
#     await __set_lnm_administrator_with_retry__()


def __dbConfiguration__():

    init_db_folder = os.path.join("db", "docker-entrypoint-initdb.d")
    try:
        os.makedirs(init_db_folder, exist_ok=False) # if it exists, an exception is thrown

        sql_folder = os.path.join("db", "sql")
        for filename in os.listdir(sql_folder):
             source_path = os.path.join(sql_folder, filename)
             target_path = os.path.join(init_db_folder, filename)

             # Vérifie si l'élément est un fichier (et non un dossier)
             if os.path.isfile(source_path):
                 # Copie le fichier
                 shutil.copy(source_path, target_path)

    except OSError as error:
        logging.info(f"{GREEN}DB already exist initialized!{NC}")

def __dbData_configuration__():

    ##########
    # Création du répertoire de données initiales
    logging.info(f"{GREEN}Configure the initial data folder{NC}")
    
    # Création du répertoire de données initiales s'il n'existe pas
    data_folder = os.path.join("db", "data")
    try:
        os.makedirs(data_folder, exist_ok=False) # if it exists, an exception is thrown

        print(f"If you want an initial data set, put it into '{data_folder}' folder with name matches with [0-9]*.sql.")
        print("Free data samples are available at 'db/freeData' folder.")
        input("Then press enter")
            
    except OSError as error:
        logging.info(f"{GREEN}Data already exist in '{data_folder}'!{NC}")

    os.chdir(DB_DIR)
    subprocess.run([sys.executable, "insertPrivateData.py"], check=True)
    os.chdir(ROOT)



#############################################################
# Lernagement Dockers

def __docker_configuration__():
    
    ##########
    # Docker configuration
    logging.info(f"{GREEN}Docker configuration{NC}")
    
    os.chdir(DOCKER_DIR)
    
    if not os.path.exists("docker-compose.yml"):
        shutil.copy("docker-compose.yml.skeleton", "docker-compose.yml")
        __searchReplaceInFile__("docker-compose.yml", "${INSTANCE_PROTOCOL}", os.environ["INSTANCE_PROTOCOL"])
        __searchReplaceInFile__("docker-compose.yml", "${INSTANCE_NAME}", os.environ["INSTANCE_NAME"])
        __searchReplaceInFile__("docker-compose.yml", "${ENV}", str(os.environ["ENV"]))
        __searchReplaceInFile__("docker-compose.yml", "${PHPMYADMIN_PORT}", str(os.environ["PHPMYADMIN_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${PHPMYADMIN_DOCKER_PORT}", str(os.environ["PHPMYADMIN_DOCKER_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${BACKEND_PYTHON_PORT}", str(os.environ["BACKEND_PYTHON_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${BACKEND_PYTHON_DOCKER_PORT}", str(os.environ["BACKEND_PYTHON_DOCKER_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${FRONT_PHP_PORT}", str(os.environ["FRONT_PHP_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${FRONT_PHP_DOCKER_PORT}", str(os.environ["FRONT_PHP_DOCKER_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${FRONT_DASH_PORT}", str(os.environ["FRONT_DASH_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${FRONT_DASH_DOCKER_PORT}", str(os.environ["FRONT_DASH_DOCKER_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${FRONT_NEXTAUTH_PORT}", str(os.environ["FRONT_NEXTAUTH_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${FRONT_NEXTAUTH_DOCKER_PORT}", str(os.environ["FRONT_NEXTAUTH_DOCKER_PORT"]))
        __searchReplaceInFile__("docker-compose.yml", "${SSL_INTERNAL_DIR}", str(os.environ["SSL_INTERNAL_DIR"]))
        __searchReplaceInFile__("docker-compose.yml", "${SSL_EXTERNAL_DIR}", str(os.environ["SSL_EXTERNAL_DIR"]))
        __searchReplaceInFile__("docker-compose.yml", "${DOCKER_SSL_INTERNAL_DIR}", str(os.environ["DOCKER_SSL_INTERNAL_DIR"]))
        __searchReplaceInFile__("docker-compose.yml", "${DOCKER_SSL_EXTERNAL_DIR}", str(os.environ["DOCKER_SSL_EXTERNAL_DIR"]))
    elif(os.path.getmtime("docker-compose.yml.skeleton") > os.path.getmtime("docker-compose.yml")):
        logging.warning(f"{YELLOW}docker-compose.yml.skeleton has been updated, your docker-compose.yml can be deprecated{NC}")

    os.chdir(ROOT)



async def __run_dockers__(docker_option):
    
    ##########
    # Run Docker
    logging.info(f"{GREEN}Run Docker{NC}")
    
    os.chdir(DOCKER_DIR)

    docker_compose_cmd = os.environ["DOCKER_COMPOSE_COMMAND"].split(" ") + ["up"] + (docker_option or [])

    env = {**os.environ, "COMPOSE_MENU": "false"}
    proc = await asyncio.create_subprocess_exec(
        *docker_compose_cmd,
        env=env,
        stdout=None, #asyncio.subprocess.PIPE,
        stderr=None, #asyncio.subprocess.PIPE
    )

    #await proc.wait()
    try:
        await proc.wait()
    except asyncio.CancelledError:
        logging.warning("Docker compose arrêté par l'utilisateur")
        proc.terminate()  # Arrête proprement les conteneurs
        raise
    except Exception as e:
        logging.error(f"Erreur Docker: {e}")
        raise
        
    os.chdir(ROOT)
    return "done"


def __is_compose_running(project_name: str, docker_compose_command: str = "docker compose") -> bool:
    """
    Vérifie si un docker compose est en cours d'exécution.

    Args:
        project_name: Nom du projet docker compose (COMPOSE_PROJECT_NAME)
        docker_compose_command: Commande docker compose à utiliser

    Returns:
        True si au moins un container du projet est en cours d'exécution
    """
    try:
        result = subprocess.run(
            [*docker_compose_command.split(), "ls", "--filter", f"name={project_name}", "--format", "json"],
            capture_output=True,
            text=True,
            check=True
        )

        import json
        projects = json.loads(result.stdout)

        return any(
            p["Name"] == project_name and p["Status"].startswith("running")
            for p in projects
        )

    except subprocess.CalledProcessError:
        return False

def __db_volume_exists__() -> bool:
    volume = os.environ["COMPOSE_PROJECT_NAME"] + "_learnagement_persistent_db_" + os.environ["INSTANCE_NAME"]
    result = subprocess.run(os.environ["DOCKER_COMMAND"].split(" ") + ["volume", "inspect", volume],
                            capture_output=True)
    return result.returncode == 0

def __validate_env__(ctx, param, value):
    if not value in envs:
        logging.error(f"{RED}env must be :" + ", ".join(envs) + "{NC}")
        raise click.BadParameter("env must be :" + ", ".join(envs))
    return value


#############################################################
# Lernagement command options

def switch_to_env(env):

    old_env = previous_env()["ENV"]
    if env == old_env:
        return

    logging.info(f"{GREEN}Switch to env: {old_env} -> {env}{NC}")

    compose_file = os.path.join("docker", "docker-compose.yml")
    if os.path.exists(compose_file):
        os.remove(compose_file)

    os.remove(".env")
    load_env(env)

    dotenv.load_dotenv(override=True)  # sinon les anciennes valeurs restent dans os.environ

def __from_scratch__():
    """
    remove all conf and data
    """

    dotenv.load_dotenv()

    if __is_compose_running(os.environ["COMPOSE_PROJECT_NAME"], os.environ["DOCKER_COMPOSE_COMMAND"]):
        logging.warning(f"{YELLOW}Instance running, it cannot be reset from scratch{NC}")
        return

    ##########
    # Clean up App from scratch
    logging.warning(f"{RED}Clean up App from scratch{NC}")
    logging.warning(f"{RED}The application must be stopped{NC}")

    # ToDo Check if app runs

    if "YES" == input(
            "Are you sure (YES/NO)? NO INITIAL DATA OR CUSTOMIZED CONFIGURATION CAN BE RECOVERED! ") and "YES" == input(
            "Are you realy sure(YES/NO)? don't cry if you've lost anything! "):
        try:
            if os.name == 'nt':
                prog = subprocess.Popen(os.environ["DOCKER_COMMAND"].split(" ") + ['volume', 'rm', os.environ[
                    "COMPOSE_PROJECT_NAME"] + '_learnagement_persistent_db_' + os.environ["INSTANCE_NAME"]])
                prog.communicate()
            else:
                subprocess.run(os.environ["DOCKER_COMMAND"].split(" ") + ["volume", "rm", os.environ[
                    "COMPOSE_PROJECT_NAME"] + "_learnagement_persistent_db_" + os.environ["INSTANCE_NAME"]], check=True)
        except subprocess.CalledProcessError as e:
            logging.exception(e.output)

        try:
            # Never delete user data !!!
            #shutil.rmtree(os.path.join("db", "data"), ignore_errors=True)
            shutil.rmtree(os.path.join("db", "docker-entrypoint-initdb.d"), ignore_errors=True)
            os.remove(os.path.join("docker", "docker-compose.yml"))
        except FileNotFoundError as e:
            logging.exception(e)

        remove_env_file()

        logging.info(f"{GREEN}The application was reset to its initial state.{NC}")


async def __start__(docker_option=None, restore=False):
    dotenv.load_dotenv()

    if not docker_option:
        docker_option = []

    # restore: db/docker-entrypoint-initdb.d already built by db_backup.prepare_restore
    # (schema scripts + backup in version order); db/data must not be added on top.
    __dbConfiguration__()
    if not restore:
        __dbData_configuration__()

    if os.environ["ENV"] == "prod" and os.getenv("TRAEFIK_MODE") == "local":
        from Learnagement_Security import generate_traefik_local_cert  # adaptez le nom du module
        generate_traefik_local_cert()
    docker_compose.gen_docker_compose_yml(containers[os.environ["ENV"]])

    __security_check()

    container_name = os.environ["MYSQL_SERVER"]

    docker_task = asyncio.create_task(__run_dockers__(docker_option))
    health_task = asyncio.create_task(__wait_for_mysql_healthy__(container_name))

    done, pending = await asyncio.wait(
        {docker_task, health_task},
        return_when=asyncio.FIRST_COMPLETED
    )

    if docker_task in done:
        # Docker a échoué → annule l'attente de MySQL
        if docker_task.exception():
            health_task.cancel()
            raise docker_task.exception()
        # Docker a fini (Ctrl+C) → arrête tout
        health_task.cancel()
        return

    await __set_lnm_administrator_with_retry__()

    # Waits all dockers healthy
    await docker.__wait_for_all_dockers_ready__()

    await __log_access_urls__()
    logging.info(f"{GREEN}Admin is deactivated by default{NC}")

    await docker_task

def __stop__():
    dotenv.load_dotenv()
    ##########
    # Stop App
    logging.info(f"{GREEN}Stop App{NC}")

    os.chdir(DOCKER_DIR)

    if os.name == 'nt':
        # prog = subprocess.Popen(['runas', '/noprofile', '/user:Administrator', 'docker-compose up'],stdin=subprocess.PIPE)
        # prog.stdin.write(b'password')
        prog = subprocess.Popen(os.environ["DOCKER_COMPOSE_COMMAND"].split(" ") + ['down'])
        prog.communicate()
    else:
        subprocess.run(os.environ["DOCKER_COMPOSE_COMMAND"].split(" ") + ["down"], check=True)

    os.chdir(ROOT)

    logging.info(f"{GREEN}App stopped{NC}")

############################################
# Lernagement commands

@click.group(cls=DefaultGroup, default='start', default_if_no_args=True)
def cli(): pass

# Generate default .env for dev environment
@cli.command(help="Generate environment without starting the application")
@click.option("--env", type=click.Choice(envs), default="dev", help="Environment to use: " + ", ".join(envs))
def generate_env(env="dev"):
    load_env(env)


@cli.command(help="Start the application")
@click.option("--docker-options", "--docker_options", default=None, help="See docker compose options")
@click.option("--restart", is_flag=True, help="Restart the application")
@click.option("--rebuild", is_flag=True, help="Rebuild Docker images")
@click.option("--test", is_flag=True, help="Test options without starting the application")
@click.option("--from-scratch", "--from_scratch", is_flag=True, help="Reset the application to its initial state (IRREVERSIBLE)")
@click.option("--env", type=click.Choice(envs), default=None, help="Environment to use, (use previously used if not set)")
@click.option("--restore", default=None, type=click.Path(exists=True, dir_okay=False),
              help="Rebuild the DB from a backupDB file (empty DB volume required, see --from-scratch)")
def start(docker_options:str|None=None, restart:bool=False, rebuild:bool=False, test:bool=False, from_scratch:bool=False, env=None, restore=None):
    launched = False   # rien à arrêter tant que cet appel n'a pas lancé l'instance
    try:
        logging.info(f"{GREEN}Starting application with: {locals()} {NC}")


        import shlex
        docker_options = shlex.split(docker_options) if docker_options else []

        if restart:
            if test:
                logging.warning(f"{YELLOW}You cannot test restart.{NC}")
                return
            #ToDo check restart with switch env
            logging.warning(f"{YELLOW}Restart sometimes unstable.{NC}")
            __stop__()


        if from_scratch:
            __from_scratch__()

        # if env:
        #     __from_env__(env)
        #     rebuild = True

        if os.path.exists(".env"):
            # Check if instance is not already running
            old_envs = previous_env()
            if "COMPOSE_PROJECT_NAME" in old_envs.keys() and __is_compose_running(old_envs["COMPOSE_PROJECT_NAME"],
                                                                                    old_envs["DOCKER_COMPOSE_COMMAND"]):
                logging.warning(f"{YELLOW}Instance already running{NC}")
                return
            if env and env != old_envs["ENV"]:
                switch_to_env(env)
                rebuild = True
                load_env(env)
        else:
            load_env(env)

        dotenv.load_dotenv()

        if os.environ["ENV"] == "prod" and __get_git_branch() != "main":
            rebuild = True

        if restore:
            if __db_volume_exists__():
                logging.warning(f"{YELLOW}The DB volume already exists: a backup can only be restored into an "
                                f"empty DB. Use --from-scratch --restore <file> (IRREVERSIBLE).{NC}")
                return
            if test:
                db_backup.restore_plan(Path(restore))   # validates the backup only
            else:
                db_backup.prepare_restore(restore)

        launched = not test
        if rebuild and not test:
            asyncio.run(__start__(docker_option=["--build"] + docker_options, restore=bool(restore)))
            return
        if not test:
            asyncio.run(__start__(docker_options, restore=bool(restore)))
    except Exception as e:
        logging.error(f"{RED}An error occured while starting the application: {e}.{NC}")
    finally:
        if launched:
            __stop__()



def __filecmp__(file1, file2):
    """Compare deux fichiers pour vérifier s'ils sont identiques."""
    with open(file1, "r") as f1, open(file2, "r") as f2:
        return f1.read() == f2.read()

def __searchReplaceInFile__(fileName, patern, value):
    # Read in the file
    with open(fileName, 'r') as file:
        filedata = file.read()

    # Replace the target string
    filedata = filedata.replace(patern, value)
    
    # Write the file out again
    with open(fileName, 'w') as file:
        file.write(filedata)

@cli.command(help="Backup the database data, tagged with the DB schema version")
@click.option("--backup_folder", "--backup-folder", default="db/backup", help="Destination folder")
@click.option("--schema-version", "--schema_version", default=None,
              help="Force the schema version written in the backup (e.g. 0.4.0) if it cannot be detected")
def backupDB(backup_folder="db/backup", schema_version=None):
    """
    Data only (no structure, no views, no triggers) + schema version, in a single file
    V<version>__backup_<instance>_<date>.sql. Reload it with: start --restore <file>
    """
    dotenv.load_dotenv()
    logging.info(f"{GREEN}BackUp DB{NC}")
    try:
        db_backup.perform_backup(backup_folder, schema_version)
    except Exception as e:
        logging.error(f"{RED}Backup failed: {e}{NC}")
        sys.exit(1)

@cli.command(help="Stop application")
def stop():
    __stop__()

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