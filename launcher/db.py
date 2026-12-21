import asyncio
import logging
import os
import shutil
import subprocess
import sys

from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from launcher.config import RED, GREEN, NC
from launcher.paths import ROOT, DB_DIR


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

    init_db_folder = os.path.join("database", "docker-entrypoint-initdb.d")
    try:
        os.makedirs(init_db_folder, exist_ok=False) # if it exists, an exception is thrown

        sql_folder = os.path.join("database", "migrations")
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
    data_folder = os.path.join("database", "data")
    try:
        os.makedirs(data_folder, exist_ok=False) # if it exists, an exception is thrown

        print(f"If you want an initial data set, put it into '{data_folder}' folder with name matches with [0-9]*.sql.")
        print("Free data samples are available at 'database/open-data' folder.")
        input("Then press enter")
            
    except OSError as error:
        logging.info(f"{GREEN}Data already exist in '{data_folder}'!{NC}")

    os.chdir(DB_DIR)
    subprocess.run([sys.executable, "insertPrivateData.py"], check=True)
    os.chdir(ROOT)


def __db_volume_exists__() -> bool:
    volume = os.environ["COMPOSE_PROJECT_NAME"] + "_learnagement_persistent_db_" + os.environ["INSTANCE_NAME"]
    result = subprocess.run(os.environ["DOCKER_COMMAND"].split(" ") + ["volume", "inspect", volume],
                            capture_output=True)
    return result.returncode == 0
