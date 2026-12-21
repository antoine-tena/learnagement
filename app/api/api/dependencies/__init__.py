import dotenv
import re

from auth.authenticate_tools import decode_access_token
#import mysql.connector
from sqlalchemy import text
from sqlalchemy.exc import TimeoutError as PoolTimeout, SQLAlchemyError
from sqlalchemy.engine import Connection

from db.connection import get_connection, get_read_connection
from models.request import SQLRequest
from models.token import TokenData
from models.user import User, UserInDB
from core.security import SECRET_KEY, ALGORITHM, oauth2_scheme
from core.logging import logger, compact_sql

from typing import Annotated

import jwt
from jwt.exceptions import InvalidTokenError

from fastapi import Header, HTTPException, Depends, status

from access_control.checker import check_access



dotenv.load_dotenv("../.env")

from api.dependencies.user_loader import (
    _fetch_administratif,
    _fetch_enseignant,
    _fetch_etudiant,
    get_user,
    load_enseignant_responsibilities,
)
from api.dependencies.auth_deps import (
    get_token_header,
    get_query_token,
    get_current_user,
    get_current_active_user,
)
from api.dependencies.sql_executor import (
    _PYFORMAT,
    _to_named,
    _execute,
    db_request,
)


###################################

def main():
    return True

if __name__ == '__main__':
    main()
