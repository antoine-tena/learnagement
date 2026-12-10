"""Les requêtes que les modules déclarent, retrouvées par import dynamique."""

import importlib
import pkgutil
from typing import Any

# Les deux noms sous lesquels un module déclare ses requêtes
QUERY_ATTRIBUTES = ("__requests", "ACCESS_QUERIES")


def get_all_requests(package_name: str) -> dict[str, Any]:
    """Les requêtes de chaque module du paquet, sous-paquets compris : {module: requêtes}."""
    package = importlib.import_module(package_name)
    queries_by_module = {}
    for module_info in pkgutil.walk_packages(package.__path__, f"{package_name}."):
        module = importlib.import_module(module_info.name)
        for attribute in QUERY_ATTRIBUTES:
            if hasattr(module, attribute):
                module_name = module_info.name.removeprefix(f"{package_name}.")
                queries_by_module[module_name] = getattr(module, attribute)
    return queries_by_module
