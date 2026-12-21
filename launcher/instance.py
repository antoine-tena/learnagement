import asyncio
import logging
import os
import shutil
import subprocess
import sys

import dotenv
#from dotenv import load_dotenv

from launcher import docker
from launcher import docker_compose
from launcher.access_urls import __log_access_urls__
from launcher.compose import __run_dockers__, __is_compose_running
from launcher.config import RED, GREEN, YELLOW, NC, containers
from launcher.db import __set_lnm_administrator_with_retry__, __dbConfiguration__, __dbData_configuration__
from launcher.docker import __wait_for_mysql_healthy__
from launcher.env import remove_env_file, load_env, previous_env
from launcher.git import __get_git_branch
from launcher.paths import ROOT, DOCKER_DIR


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


#############################################################
# Lernagement command options

def switch_to_env(env):

    old_env = previous_env()["ENV"]
    if env == old_env:
        return

    logging.info(f"{GREEN}Switch to env: {old_env} -> {env}{NC}")

    compose_file = os.path.join("deploy", "docker-compose.yml")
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
            #shutil.rmtree(os.path.join("database", "data"), ignore_errors=True)
            shutil.rmtree(os.path.join("database", "docker-entrypoint-initdb.d"), ignore_errors=True)
            os.remove(os.path.join("deploy", "docker-compose.yml"))
        except FileNotFoundError as e:
            logging.exception(e)

        remove_env_file()

        logging.info(f"{GREEN}The application was reset to its initial state.{NC}")


async def __start__(docker_option=None, restore=False):
    dotenv.load_dotenv()

    if not docker_option:
        docker_option = []

    # restore: database/docker-entrypoint-initdb.d already built by db_backup.prepare_restore
    # (schema scripts + backup in version order); database/data must not be added on top.
    __dbConfiguration__()
    if not restore:
        __dbData_configuration__()

    if os.environ["ENV"] == "prod" and os.getenv("TRAEFIK_MODE") == "local":
        from launcher.security import generate_traefik_local_cert  # adaptez le nom du module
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
