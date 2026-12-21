import asyncio
import logging
import os
import sys
from pathlib import Path

import click
import dotenv
from click_default_group import DefaultGroup

from launcher import db_backup
from launcher.compose import __is_compose_running
from launcher.config import RED, GREEN, YELLOW, NC, envs
from launcher.db import __db_volume_exists__
from launcher.env import load_env, previous_env
from launcher.git import __get_git_branch
from launcher.instance import switch_to_env, __from_scratch__, __start__, __stop__


def __validate_env__(ctx, param, value):
    if not value in envs:
        logging.error(f"{RED}env must be :" + ", ".join(envs) + "{NC}")
        raise click.BadParameter("env must be :" + ", ".join(envs))
    return value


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

        if rebuild and not test:
            asyncio.run(__start__(docker_option=["--build"] + docker_options, restore=bool(restore)))
            return
        if not test:
            asyncio.run(__start__(docker_options, restore=bool(restore)))
    except Exception as e:
        logging.error(f"{RED}An error occured while starting the application: {e}.{NC}")
    finally:
        __stop__()


@cli.command(help="Backup the database data, tagged with the DB schema version")
@click.option("--backup_folder", "--backup-folder", default="database/backup", help="Destination folder")
@click.option("--schema-version", "--schema_version", default=None,
              help="Force the schema version written in the backup (e.g. 0.4.0) if it cannot be detected")
def backupDB(backup_folder="database/backup", schema_version=None):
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
