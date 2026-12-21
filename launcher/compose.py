import asyncio
import logging
import os
import shutil
import subprocess

from launcher.config import GREEN, YELLOW, NC
from launcher.paths import ROOT, DOCKER_DIR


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
