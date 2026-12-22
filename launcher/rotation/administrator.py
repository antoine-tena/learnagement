"""Le compte administrateur de l'application : son mot de passe est dans `.env` et la base."""

from collections.abc import Callable

from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from launcher.rotation.catalog import ADMINISTRATOR_KEY
from launcher.rotation.context import RotationContext
from launcher.rotation.errors import RotationError
from launcher.rotation.steps import Step

OLD_HASH_NOTE = "ROTATION_OLD_ADMIN_HASH"
_MAIL = "administrator@lnm.fr"
_SELECT = f"SELECT password FROM LNM_administratif WHERE mail='{_MAIL}';"

password_hash = PasswordHash((BcryptHasher(),))

type Query = Callable[[str], str]


def current_hash(query: Query) -> str:
    """Le mot de passe haché de la base, vide sans compte ou sur une base jamais initialisée."""
    try:
        answer = query(_SELECT).strip()
    except RotationError as error:
        if "exist" not in str(error):
            raise
        return ""
    return "" if answer == "NULL" else answer


def _store(query: Query, hashed: str) -> None:
    if "'" in hashed or "\\" in hashed:
        raise RotationError("Le mot de passe de l'administrateur en base n'est pas un hachage.")
    query(f"UPDATE LNM_administratif SET password='{hashed}' WHERE mail='{_MAIL}';")


def _apply(context: RotationContext, query: Query) -> None:
    if context.notes.get(OLD_HASH_NOTE):
        _store(query, password_hash.hash(context.new[ADMINISTRATOR_KEY]))


def _revert(context: RotationContext, query: Query) -> None:
    old_hash = context.notes.get(OLD_HASH_NOTE)
    if old_hash:
        _store(query, old_hash)


def _verify(context: RotationContext, query: Query) -> None:
    if not context.notes.get(OLD_HASH_NOTE):
        return
    if not password_hash.verify(context.new[ADMINISTRATOR_KEY], current_hash(query)):
        raise RotationError("Le nouveau mot de passe de l'administrateur n'est pas pris.")


def _remember(context: RotationContext, query: Query) -> None:
    context.notes[OLD_HASH_NOTE] = current_hash(query)


def administrator_step(context: RotationContext, query: Query) -> Step:
    return Step(
        "compte administrator@lnm.fr",
        apply=lambda: _apply(context, query),
        revert=lambda: _revert(context, query),
        check=lambda: _remember(context, query),
        verify=lambda: _verify(context, query),
    )
