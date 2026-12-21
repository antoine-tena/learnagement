import logging
import os

import dotenv
#from dotenv import dotenv_values
#from sympy.polys.domains import domain

from launcher.config import YELLOW, NC, envs, RED
from launcher.env.files import __load_env_file, save_env_file, __set_env
from launcher.env.generate import __generate_base_env
from launcher.tools import __ask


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
