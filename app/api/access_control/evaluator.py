from collections.abc import Callable
from typing import cast

from access_control.responsibilities import (
    has_all_responsibilities,
    has_any_of_responsibilities,
    has_hierarchy_responsibilities,
    parse_responsibility,
)
from access_control.types import AccessRule
from models.user import User


def evaluate_rule(
    rule: AccessRule,
    user: User | None,
    params: dict[str, object] | None,
) -> bool:
    """
    Point d'entrée principal. Évalue si user satisfait la règle d'accès.
    Résout d'abord les lambdas, puis dispatche selon le type de règle.
    """
    if callable(rule):
        rule = rule(params, user)

    if isinstance(rule, str):
        return _evaluate_string(rule, user)

    if isinstance(rule, list):
        return _evaluate_role_list(rule, user)

    if isinstance(rule, dict):
        return _evaluate_dict(rule, user, params)

    raise ValueError(f"Type de règle non supporté : {type(rule)}")


def _evaluate_string(rule: str, user: User | None) -> bool:
    """
    "anonymous"      -> toujours autorisé
    "connected_user" -> autorisé si authentifié
    """
    if rule == "anonymous":
        return True

    if rule == "connected_user":
        return user is not None

    raise ValueError(f"Valeur de règle string inconnue : '{rule}'")


def _evaluate_role_list(roles: list[str], user: User | None) -> bool:
    """L'utilisateur doit avoir AU MOINS UN des rôles listés."""
    if not roles or user is None:
        return False

    intersection = [role for role in user.roles if role in roles]
    return len(intersection) > 0


def _evaluate_dict(
    rule: dict[str, object],
    user: User | None,
    params: dict[str, object] | None,
) -> bool:
    """
    Dictionnaire de conditions — l'utilisateur doit satisfaire AU MOINS UNE entrée.

    Clés supportées :
      "roles"     -> list[str]  : au moins un rôle
      "any"       -> list[dict] : au moins une des responsabilités
      "all"       -> list[dict] : toutes les responsabilités
      "hierarchy" -> list[dict] : préfixe valide de la hiérarchie
      "owner"     -> dict{role, id} : les données appartiennent à l'utilisateur
      "predicate" -> fct(user, params) -> bool
    """
    if user is None:
        return False

    return any(_evaluate_dict_entry(key, value, user, params) for key, value in rule.items())


def _evaluate_dict_entry(
    key: str,
    value: object,
    user: User,
    params: dict[str, object] | None,
) -> bool:
    if key == "roles":
        return _evaluate_role_list(cast("list[str]", value), user)
    if key == "any":
        resps = [parse_responsibility(r) for r in cast("list[dict[str, object]]", value)]
        return has_any_of_responsibilities(user, resps)
    if key == "all":
        resps = [parse_responsibility(r) for r in cast("list[dict[str, object]]", value)]
        return has_all_responsibilities(user, resps)
    if key == "hierarchy":
        resps = [parse_responsibility(r) for r in cast("list[dict[str, object]]", value)]
        return has_hierarchy_responsibilities(user, resps)
    if key == "owner":
        owner = cast("dict[str, str]", value)
        role_ok = owner["role"] == "any" or user.main_role == owner["role"]
        return role_ok and user.id == (params or {}).get(owner["id"])
    if key == "predicate":
        fn = cast("Callable[[User, dict[str, object] | None], bool]", value)
        return bool(fn(user, params))

    raise ValueError(f"Clé de règle inconnue dans le dictionnaire : '{key}'")
